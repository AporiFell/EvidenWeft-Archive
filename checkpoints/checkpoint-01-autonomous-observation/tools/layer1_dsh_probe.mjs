import assert from 'node:assert/strict'
import { createHash, randomUUID } from 'node:crypto'
import { readFile, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

export const name = 'bm01-layer1-probe'
export const inject = ['tools', 'agents', 'llm', 'deepseekAccount']

function imageFormat(buf) {
  if (buf.length >= 8 && buf[0] === 0x89 && buf[1] === 0x50 && buf[2] === 0x4e && buf[3] === 0x47) return 'png'
  if (buf.length >= 3 && buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff) return 'jpeg'
  if (buf.length >= 12 && buf.subarray(0, 4).toString('ascii') === 'RIFF' && buf.subarray(8, 12).toString('ascii') === 'WEBP') return 'webp'
  return 'unknown'
}

export function apply(ctx, config) {
  let intercepted = 0
  const result = {
    condition: config.condition,
    paid_model_requests: 0,
    provider_start_intercepted: 0,
    checks: {},
    timings_ms: {},
    attachments_verified: [],
  }

  let readyResolve
  const appReady = new Promise((resolve) => {
    readyResolve = resolve
  })
  ctx.on('ready', () => readyResolve())

  const guard = async () => {
    intercepted++
    result.provider_start_intercepted = intercepted
    await checks.catch(() => {})
    await writeFile(config.out, JSON.stringify(result, null, 2))
    throw new Error('BM01_NO_PAID_PREFLIGHT: generation blocked before provider dispatch')
  }
  ctx.llm.prepareCall = guard
  ctx.llm.stream = guard

  const checks = runAll().catch((error) => {
    result.finish = 'failed'
    result.error = String(error?.stack || error)
    return result
  })
  checks.catch(() => {})

  async function runAll() {
    await Promise.race([
      appReady,
      new Promise((resolve) => setTimeout(resolve, 30000)),
    ])
    if (config.checkAccount) {
      const state = await ctx.deepseekAccount.getState()
      const balance = await ctx.deepseekAccount.getBalance({
        version: '0.2.0-rc.2',
        locale: 'zh-TW',
        timezoneOffsetSeconds: 28800,
      })
      const funds = [...(balance?.value || []), ...(balance?.bonusWallets || [])]
      const available = funds.reduce((sum, w) => sum + Number(w.balance) * (w.currency === 'USD' ? 6.5 : 1), 0)
      result.account = {
        status: state?.status ?? null,
        wallet_status: balance?.status ?? null,
        available_cny_approx: Math.round(available * 100) / 100,
        usable: state?.status === 'credential-stored' && balance?.status === 'ready' && available >= 5,
      }
    }

    const handle = await ctx.agents.create({
      sessionId: randomUUID(),
      meta: { cwd: config.work },
      agentOptions: {
        provider: 'deepseek-account',
        model: 'deepseek-flash',
        reasoningEffort: 'max',
        maxTokens: 32768,
      },
    })
    const actor = handle.agent
    const schemas = ctx.tools.schemas(actor)
    result.tool_count = schemas.length
    result.tool_names = schemas.map((s) => s.name).sort()
    result.tool_schema_bytes = Buffer.byteLength(JSON.stringify(schemas), 'utf8')

    const execTool = async (toolName, args, expectError = false) => {
      const t0 = performance.now()
      let res
      let thrown = null
      try {
        res = await ctx.tools.execute({
          name: toolName,
          arguments: args,
          callId: randomUUID(),
          agent: actor,
          signal: new AbortController().signal,
        })
      } catch (err) {
        thrown = String(err?.message || err)
      }
      const ms = Math.round(performance.now() - t0)
      const isErr = Boolean(thrown) || Boolean(res?.isError)
      if (!expectError && isErr) {
        throw new Error(`Unexpected failure in ${toolName}: ${thrown || JSON.stringify(res).slice(0, 600)}`)
      }
      const textBlocks = (res?.content || []).filter((b) => b.type === 'text').map((b) => b.text)
      const imageBlocks = (res?.content || []).filter((b) => b.type === 'image')
      const verifiedImages = []
      for (const blk of imageBlocks) {
        const att = blk.attachment
        assert.ok(att?.attachmentId?.startsWith('sha256:'), 'missing attachmentId')
        const hash = att.attachmentId.slice(7)
        const diskPath = join(config.home, 'attachments', 'v1', 'objects', hash.slice(0, 2), hash)
        const bytes = await readFile(diskPath)
        const actualHash = createHash('sha256').update(bytes).digest('hex')
        assert.equal(actualHash, hash, 'attachment sha256 mismatch on disk')
        assert.equal(bytes.length, att.bytes, 'attachment byte length mismatch')
        const fmt = imageFormat(bytes)
        const rec = {
          tool: toolName,
          attachmentId: att.attachmentId,
          width: att.width,
          height: att.height,
          bytes: att.bytes,
          format: fmt,
          mediaType: att.mediaType,
          name: att.name,
        }
        verifiedImages.push(rec)
        result.attachments_verified.push(rec)
      }
      return {
        ms,
        isError: isErr,
        thrown,
        value: res?.value ?? null,
        text: textBlocks.join('\n'),
        images: verifiedImages,
      }
    }

    const cond = config.condition
    const vMicro = config.media.M02_micro_transient
    const vSameA = config.media.M06_same_endpoints_a
    const vLong = config.media.M08_long_monitor
    const vMissing = join(config.work, 'does_not_exist_12345.mp4')

    if (cond === 'A' || cond === 'B' || cond === 'C') {
      // 1. Error before video_open
      const goalBeforeOpen = await execTool('observation_goal', { goal: 'Test before open' }, true)
      result.checks.error_goal_before_open = goalBeforeOpen.isError

      // 2. Error on missing file
      const badOpen = await execTool('video_open', { path: vMissing }, true)
      result.checks.error_missing_file = badOpen.isError

      // 3. Cold video_open on M02_micro_transient
      const openCold = await execTool('video_open', { path: vMicro })
      result.timings_ms.open_cold_m02 = openCold.ms
      result.checks.open_cold = openCold.value

      // 4. Warm video_open on M02_micro_transient (cache hit)
      const openWarm = await execTool('video_open', { path: vMicro })
      result.timings_ms.open_warm_m02 = openWarm.ms
      result.checks.warm_reused_index = Boolean(openWarm.value?.reused_index)
      assert.equal(openCold.value.video_sha256, openWarm.value.video_sha256)

      // 5. Purpose gate: delivery_request before observation_goal must fail
      const delivNoGoal = await execTool('delivery_request', { pts: [0], reason: 'No goal test' }, true)
      result.checks.purpose_gate_blocks_without_goal = delivNoGoal.isError

      // 6. Set observation goal
      const goalOk = await execTool('observation_goal', { goal: 'Layer 1 deterministic verification' })
      result.checks.goal_recorded = !goalOk.isError

      // 7. Catalog overview (metadata only, zero images)
      const cat = await execTool('catalog_search', { mode: 'overview', page_size: 12 })
      result.checks.catalog_zero_images = cat.images.length === 0
      result.timings_ms.catalog_search = cat.ms

      // 8. Access exact micro-transient PTS (14200, 14400, 14640) — including off-catalog/non-nominated PTS
      const deliv = await execTool('delivery_request', {
        pts: [0, 14200, 14400, 14640, 29960],
        reason: 'Verify direct PTS delivery including transient 14.20-14.64s',
      })
      result.timings_ms.delivery_5_frames = deliv.ms
      result.checks.direct_pts_images = deliv.images.length
      assert.equal(deliv.images.length, 5)
      assert.deepEqual([deliv.images[0].width, deliv.images[0].height], [1280, 720])

      // 9. Local range resampling via source_resample
      const resamp = await execTool('source_resample', {
        start: 14.0,
        end: 15.0,
        count: 6,
        page_size: 6,
        reason: 'Verify dense local window resampling',
      })
      result.timings_ms.source_resample_6 = resamp.ms
      result.checks.resample_images = resamp.images.length
      assert.equal(resamp.images.length, 6)

      // 10. Invalid PTS / out-of-range error recovery
      const badPts = await execTool('delivery_request', { pts: [9999999], reason: 'Out of range' }, true)
      result.checks.error_out_of_range_pts = badPts.isError

      if (cond === 'B' || cond === 'C') {
        // 11. Spatial local crop on delivered frame
        const m = deliv.text.match(/evidence_id=(ev-[a-f0-9]+)/)
        assert.ok(m, 'evidence_id expected in delivery_request output')
        const evId = m[1]
        const crop = await execTool('evidence_crop', {
          evidence_id: evId,
          native_xywh: [80, 170, 450, 160],
          scale: 2.0,
          reason: 'Verify local spatial crop on badge S-03',
        })
        result.checks.crop_images = crop.images.length
        assert.equal(crop.images.length, 1)

        // 12. Invalid crop rect error recovery
        const badCrop = await execTool('evidence_crop', {
          evidence_id: evId,
          native_xywh: [5000, 5000, 200, 200],
          reason: 'Out of bounds crop',
        }, true)
        result.checks.error_oob_crop = badCrop.isError

        // 13. visual_compare lossless JSON check (both normal pair & empty-local-regions pair)
        const cmpTrans = await execTool('visual_compare', { pts_a: 14000, pts_b: 14400, include_matches: true })
        const cmpSame = await execTool('visual_compare', { pts_a: 0, pts_b: 14000, include_matches: true })
        const cmpSamePts = await execTool('visual_compare', { pts_a: 14000, pts_b: 14000 }, true)
        result.checks.visual_compare_transient = JSON.parse(cmpTrans.text)
        result.checks.visual_compare_no_error = !cmpSame.isError
        result.checks.visual_compare_same_pts_rejected = cmpSamePts.isError

        // 14. AMR scope & refine (zero images)
        const amr = await execTool('amr_scope', {
          bounds_pts: [13000, 16000],
          reason: 'Verify AMR scope creation',
        })
        result.checks.amr_scope_ok = !amr.isError && amr.images.length === 0
      }

      if (cond === 'C') {
        // 15. PrediLoom requirement_query & requirement_expand
        const rq = await execTool('requirement_query', { include_live_weights: true })
        const rqVal = JSON.parse(rq.text)
        result.checks.prediloom_attr_count = Object.keys(rqVal.attribute_descriptions || {}).length
        const handleId = rqVal.compatible?.[0]?.details
        if (handleId) {
          const rexp = await execTool('requirement_expand', { handle: handleId })
          result.checks.prediloom_expand_ok = !rexp.isError && rexp.images.length === 0
        }
      }

      // 16. Long video (240s) open cold time
      const openLong = await execTool('video_open', { path: vLong })
      result.timings_ms.open_cold_m08_240s = openLong.ms
      result.checks.long_video_frames = openLong.value?.source_frames
    }

    if (cond === 'P1') {
      // dsh-video-storyboard
      // 1. Error on missing file
      const badProbe = await execTool('video_probe', { input: vMissing }, true)
      result.checks.error_missing_file = badProbe.isError

      // 2. video_probe on M02_micro_transient (zero images)
      const probe = await execTool('video_probe', { input: vMicro })
      result.timings_ms.probe_m02 = probe.ms
      result.checks.probe_zero_images = probe.images.length === 0
      result.checks.probe_text = probe.text

      // 3. video_storyboard dryRun on M02 (zero images)
      const dry = await execTool('video_storyboard', { input: vMicro, dryRun: true })
      result.timings_ms.storyboard_dryrun_m02 = dry.ms
      result.checks.dryrun_zero_images = dry.images.length === 0
      result.checks.dryrun_text = dry.text

      // 4. video_storyboard cold on M02
      const sbCold = await execTool('video_storyboard', { input: vMicro })
      result.timings_ms.storyboard_cold_m02 = sbCold.ms
      result.checks.storyboard_images = sbCold.images.length
      result.checks.storyboard_text = sbCold.text

      // 5. video_storyboard warm on M02 (cache hit)
      const sbWarm = await execTool('video_storyboard', { input: vMicro })
      result.timings_ms.storyboard_warm_m02 = sbWarm.ms
      result.checks.storyboard_warm_same_images =
        sbCold.images.map((x) => x.attachmentId).join(',') === sbWarm.images.map((x) => x.attachmentId).join(',')

      // 6. video_zoom on narrow window around 14.20-14.68s
      const zoom = await execTool('video_zoom', { input: vMicro, from: 13.5, to: 15.5, maxFrames: 9 })
      result.timings_ms.zoom_m02 = zoom.ms
      result.checks.zoom_images = zoom.images.length
      result.checks.zoom_text = zoom.text

      // 7. video_storyboard on same-endpoints clip A (check whether intermediate changes detected)
      const sbSameA = await execTool('video_storyboard', { input: vSameA })
      result.timings_ms.storyboard_cold_m06 = sbSameA.ms
      result.checks.same_endpoints_a_images = sbSameA.images.length
      result.checks.same_endpoints_a_text = sbSameA.text

      // 8. video_storyboard on 240s long video M08 (default auto / segment)
      const sbLong = await execTool('video_storyboard', { input: vLong, from: 0, segment: 240 })
      result.timings_ms.storyboard_cold_m08_240s = sbLong.ms
      result.checks.long_video_images = sbLong.images.length
      result.checks.long_video_text = sbLong.text

      // 9. video_locate on silent video (graceful degradation / error handling)
      const loc = await execTool('video_locate', { input: vMicro, query: 'error' }, true)
      result.checks.locate_on_silent_video = { isError: loc.isError, text: loc.text.slice(0, 300), thrown: loc.thrown }

      // 10. Invalid zoom cellId error recovery
      const badZoom = await execTool('video_zoom', { input: vMicro, cellId: 9999 }, true)
      result.checks.error_invalid_cellid = badZoom.isError
    }

    if (cond === 'P2') {
      // watch-skill via dsh-mcp-client (tools prefixed mcp__watch_skill__)
      const tName = (raw) => {
        const prefixed = `mcp__watch_skill__${raw}`
        assert.ok(result.tool_names.includes(prefixed), `Missing MCP tool ${prefixed}`)
        return prefixed
      }

      // 1. list_videos on empty index
      const emptyList = await execTool(tName('list_videos'), {})
      result.checks.initial_list_empty = !emptyList.isError

      // 2. watch_video on missing file (structured error)
      const badWatch = await execTool(tName('watch_video'), { source: vMissing }, true)
      result.checks.error_missing_file_text = badWatch.text.slice(0, 400)

      // 3. watch_video cold on M02_micro_transient
      const wCold = await execTool(tName('watch_video'), { source: vMicro })
      result.timings_ms.watch_cold_m02 = wCold.ms
      result.checks.watch_m02_images = wCold.images.length
      result.checks.watch_m02_text = wCold.text.slice(0, 1500)
      const vidMatch = wCold.text.match(/video_id:\s*([A-Za-z0-9_-]+)/)
      const videoId = vidMatch?.[1] || vMicro

      // 4. ask_video warm on M02 (text-first vs include_frames=true)
      const askNoFrames = await execTool(tName('ask_video'), { video: videoId, question: 'What does BADGE S-03 show?', include_frames: false })
      result.timings_ms.ask_m02_no_frames = askNoFrames.ms
      result.checks.ask_no_frames_images = askNoFrames.images.length
      result.checks.ask_no_frames_text = askNoFrames.text.slice(0, 800)

      const askWithFrames = await execTool(tName('ask_video'), { video: videoId, question: 'What does BADGE S-03 show?', include_frames: true, max_frames: 6 })
      result.timings_ms.ask_m02_with_frames = askWithFrames.ms
      result.checks.ask_with_frames_images = askWithFrames.images.length

      // 5. get_moment around 14.4s (14s, window=4.0s)
      const mom = await execTool(tName('get_moment'), { video: videoId, timestamp: '00:14', window: 4.0 })
      result.timings_ms.get_moment_m02 = mom.ms
      result.checks.get_moment_images = mom.images.length
      result.checks.get_moment_text = mom.text.slice(0, 1000)

      // 6. watch_video focused start/end on M02 (00:13 to 00:16)
      const wFocused = await execTool(tName('watch_video'), { source: vMicro, start: '00:13', end: '00:16' })
      result.timings_ms.watch_focused_m02 = wFocused.ms
      result.checks.watch_focused_images = wFocused.images.length
      result.checks.watch_focused_text = wFocused.text.slice(0, 1000)

      // 7. watch_video on M06_same_endpoints_a
      const wSameA = await execTool(tName('watch_video'), { source: vSameA })
      result.timings_ms.watch_cold_m06 = wSameA.ms
      result.checks.watch_m06_images = wSameA.images.length
      result.checks.watch_m06_text = wSameA.text.slice(0, 1200)

      // 8. watch_video on 240s long video M08
      const wLong = await execTool(tName('watch_video'), { source: vLong })
      result.timings_ms.watch_cold_m08_240s = wLong.ms
      result.checks.watch_m08_images = wLong.images.length
      result.checks.watch_m08_text = wLong.text.slice(0, 1200)

      // 9. get_moment invalid window / nonexistent video error recovery
      const badMoment = await execTool(tName('get_moment'), { video: 'nonexistent_vid_999', timestamp: '00:10' }, true)
      result.checks.error_nonexistent_video_text = badMoment.text.slice(0, 400)
    }

    result.finish = 'passed'
    await writeFile(config.out, JSON.stringify(result, null, 2))
    return result
  }
}
