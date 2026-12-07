import assert from 'node:assert/strict'
import { randomUUID } from 'node:crypto'
import { readdir, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

export const name = 'bm01-so01-windows-probe'
export const inject = ['tools', 'agents', 'llm']

async function listFiles(root) {
  const res = []
  for (const ent of await readdir(root, { withFileTypes: true }).catch((e) => (e.code === 'ENOENT' ? [] : Promise.reject(e)))) {
    const p = join(root, ent.name)
    if (ent.isDirectory()) res.push(...(await listFiles(p)))
    else res.push(p)
  }
  return res
}

export function apply(ctx, config) {
  let intercepted = 0
  const report = {
    mode: config.mode,
    paid_model_requests: 0,
    provider_start_intercepted: 0,
    finish: 'running',
  }

  let readyResolve
  const appReady = new Promise((resolve) => {
    readyResolve = resolve
  })
  ctx.on('ready', () => readyResolve())

  const guard = async () => {
    intercepted++
    report.provider_start_intercepted = intercepted
    await workPromise.catch(() => {})
    await writeFile(config.out, JSON.stringify(report, null, 2))
    throw new Error('BM01_NO_PAID_PREFLIGHT: zero paid model calls')
  }
  ctx.llm.prepareCall = guard
  ctx.llm.stream = guard

  const workPromise = run().catch((err) => {
    report.finish = 'failed'
    report.error = String(err?.stack || err)
    return report
  })
  workPromise.catch(() => {})

  async function run() {
    await Promise.race([appReady, new Promise((resolve) => setTimeout(resolve, 30000))])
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
    const snapshot = () => {
      const s = ctx.tools.schemas(actor)
      return {
        tool_count: s.length,
        tool_names: s.map((x) => x.name).sort(),
        schema_bytes: Buffer.byteLength(JSON.stringify(s), 'utf8'),
      }
    }
    const execTool = async (toolName, args, opts = {}) => {
      let res
      let thrown = null
      try {
        res = await ctx.tools.execute({
          name: toolName,
          arguments: args,
          callId: randomUUID(),
          agent: actor,
          signal: opts.signal || new AbortController().signal,
        })
      } catch (err) {
        thrown = String(err?.message || err)
      }
      const isErr = Boolean(thrown) || Boolean(res?.isError)
      if (!opts.expectError && isErr) {
        throw new Error(`Unexpected failure in ${toolName}: ${thrown || JSON.stringify(res)}`)
      }
      const text = (res?.content || []).filter((b) => b.type === 'text').map((b) => b.text).join('\n')
      return { isError: isErr, thrown, value: res?.value ?? null, text }
    }

    report.initial_surface = snapshot()

    if (config.mode === 'P2_pure_visual_isolation') {
      const wsTools = report.initial_surface.tool_names.filter((n) => n.startsWith('mcp__watch_skill__')).map((n) => n.replace(/^mcp__watch_skill__/, ''))
      const forbidden = ['verify_contract', 'get_evidence', 'loop_start', 'loop_iterate', 'loop_status', 'loop_video_gen', 'loop_game', 'loop_monitor', 'capture', 'capture_capabilities', 'doctor', 'start_live_watch', 'stop_live_watch', 'observe_live', 'get_live_status', 'ask_live', 'aligned_evidence', 'fused_timeline', 'generate_viewer', 'watch_batch', 'watch_workspace', 'workspace_delta', 'workspace_snapshot']
      const leaked = wsTools.filter((n) => forbidden.includes(n))
      assert.equal(wsTools.length, 16, `Expected 16 pure-visual watch-skill tools, got ${wsTools.length}: ${wsTools.join(',')}`)
      assert.equal(leaked.length, 0, `Forbidden tools leaked: ${leaked.join(',')}`)
      report.checks = { watch_skill_tool_count: wsTools.length, watch_skill_tools: wsTools.sort(), forbidden_leaked: leaked }
      report.final_surface = snapshot()
      report.finish = 'passed'
      await writeFile(config.out, JSON.stringify(report, null, 2))
      return report
    }

    assert.equal((await listFiles(config.cacheDir)).filter((f) => /observer-index-v5/.test(f)).length, 0)

    if (config.mode === 'C_so01_full_accept') {
      const opened = await execTool('video_open', { path: config.media.M02 })
      assert.equal(opened.value.visual_computation, 'uncomputed')
      assert.equal(opened.value.source_frames, 750)
      assert.ok(report.initial_surface.tool_names.includes('observation_query'), 'observation_query should be active in initial C core')
      const filesAfterOpen = await listFiles(config.cacheDir)
      assert.equal(filesAfterOpen.filter((f) => /\.(png|raw)$|routes\.json$|complete\.json$/.test(f)).length, 0)

      // 1. observation_query: open custom intent + bounded D2 + ROI + uncomputed scope disclosure
      const oq = await execTool('observation_query', {
        goal: 'Find transient change in center region',
        intent: 'custom_open_unlisted_intent',
        start: 12.0,
        end: 16.0,
        roi: [80, 160, 460, 200],
      })
      assert.equal(oq.value.status, 'completed')
      assert.equal(oq.value.query_understanding.not_restricted_to_enum, true)
      assert.deepEqual(oq.value.computed_scope.computed_dimensions, ['D2'])
      assert.ok(oq.value.computed_scope.uncomputed_dimensions.includes('D1'))
      assert.ok(oq.value.computed_scope.uncomputed_dimensions.includes('D6'))
      assert.ok(oq.value.boundary_note.includes('NEVER mean non-existence'))
      assert.ok(Array.isArray(oq.value.further_investigation) && oq.value.further_investigation.length >= 4)

      await execTool('observation_goal', { goal: 'SO-01 deterministic Stage 1 acceptance verification.' })

      // 2. delivery_request strict equidistant bilateral tie (20 between 0 and 40 on 25fps) + explicit snap
      const eqStrict = await execTool('delivery_request', { pts: [20], reason: 'Equidistant bilateral test' }, { expectError: true })
      assert.ok(eqStrict.isError)
      assert.ok(eqStrict.text.includes('"equidistant_tie":true') || eqStrict.text.includes('Equidistant bilateral tie'))
      assert.ok(eqStrict.text.includes('"pts":0') && eqStrict.text.includes('"pts":40'), 'Strict tie must list both 0 and 40 candidates')

      const snapAfter = await execTool('delivery_request', {
        pts: [20, 14400],
        snap_mode: 'nearest_after',
        reason: 'Explicit nearest_after alignment check',
      })
      assert.equal(snapAfter.value.images.length, 2)
      assert.ok(snapAfter.value.envelope.includes('pts=40') && snapAfter.value.envelope.includes('requested_pts=20'))

      const snapBefore = await execTool('delivery_request', {
        pts: [20],
        snap_mode: 'nearest_before',
        reason: 'Explicit nearest_before alignment check',
      })
      assert.equal(snapBefore.value.images.length, 1)
      assert.ok(snapBefore.value.envelope.includes('pts=0') && snapBefore.value.envelope.includes('requested_pts=20'))

      const ev0 = snapBefore.value.envelope.match(/evidence_id=(ev-[a-f0-9]+)/)?.[1]
      const ev40 = snapAfter.value.envelope.match(/pts=40[^\n]*evidence_id=(ev-[a-f0-9]+)/)?.[1]
      const ev14400 = snapAfter.value.envelope.match(/pts=14400[^\n]*evidence_id=(ev-[a-f0-9]+)/)?.[1]
      assert.ok(ev0 && ev40 && ev14400)

      // 3. Dynamic disclosure for localized_crop -> unlocks BOTH evidence_crop & evidence_view_pack
      const preUnlock = snapshot()
      assert.ok(!preUnlock.tool_names.includes('evidence_view_pack'), 'evidence_view_pack deferred before guide expansion')
      const unlockCrop = await execTool('observer_guide', { capability: 'original_access.localized_crop' })
      assert.ok((unlockCrop.value.newly_exposed_tools ?? []).includes('evidence_view_pack'))
      assert.ok((unlockCrop.value.newly_exposed_tools ?? []).includes('evidence_crop'))
      const postUnlock = snapshot()
      assert.ok(postUnlock.tool_names.includes('evidence_view_pack'))
      assert.ok(postUnlock.tool_names.includes('evidence_crop'))

      // Unlock evidence_reference & observation_record for provenance check
      await execTool('observer_guide', { capability: 'observation_ledger' })

      // 4. Compare all 3 crop modes: independent, native 1:1 pack, explicit scaled 2x pack
      const indCrop = await execTool('evidence_crop', {
        evidence_id: ev14400,
        native_xywh: [90, 180, 430, 140],
        scale: 1,
        reason: 'Independent crop parity check',
      })
      const indDerived = JSON.parse(indCrop.value.description).derived_id

      const pack1x = await execTool('evidence_view_pack', {
        views: [
          { evidence_id: ev14400, native_xywh: [90, 180, 430, 140], label: 't14.4s' },
          { evidence_id: ev40, native_xywh: [90, 180, 430, 140], label: 't0.04s' },
          { evidence_id: ev0, native_xywh: [90, 180, 200, 120], label: 't0.00s' },
        ],
        scale: 1,
        reason: 'Multi-timestamp native 1:1 composite test',
      })
      const pack1Meta = JSON.parse(pack1x.value.description)
      assert.equal(pack1Meta.mode, 'native_1x_composite')
      assert.equal(pack1Meta.scale, 1)
      assert.equal(pack1Meta.tile_count, 3)
      assert.equal(pack1Meta.pixel_parity_max_diff, 0)
      assert.equal(pack1Meta.pixel_parity_max_mae, 0)
      assert.equal(pack1Meta.host_attachment_dimensions_verified, true)
      assert.deepEqual(pack1Meta.tiles.map((t) => t.pts), [0, 40, 14400]) // chronological order
      const tileId0 = pack1Meta.tiles[0].derived_id

      // Citation scope + parent provenance on pack tile
      const refCheck = await execTool('evidence_reference', { ids: [tileId0, indDerived] })
      assert.equal(refCheck.value.items.length, 2)
      assert.equal(refCheck.value.items[0].parent_evidence_id, ev0)

      const recBadScope = await execTool('observation_record', {
        action: 'create',
        kind: 'direct',
        claim_scope: 'visual',
        content: 'Pack tile under visual scope must fail',
        evidence_ids: [tileId0],
      }, { expectError: true })
      assert.ok(recBadScope.isError)

      const recOkScope = await execTool('observation_record', {
        action: 'create',
        kind: 'direct',
        claim_scope: 'visual_region',
        content: 'Pack tile under visual_region passes cleanly',
        evidence_ids: [tileId0],
      })
      assert.equal(recOkScope.isError, false)

      const pack2x = await execTool('evidence_view_pack', {
        views: [
          { pts: 0, native_xywh: [90, 180, 200, 100] },
          { pts: 40, native_xywh: [90, 180, 200, 100] },
        ],
        scale: 2,
        reason: 'Explicit 2x scaled composite test',
      })
      const pack2Meta = JSON.parse(pack2x.value.description)
      assert.equal(pack2Meta.mode, 'explicit_scaled_composite')
      assert.equal(pack2Meta.tiles[0].panel_xywh[2], 400)
      assert.equal(pack2Meta.tiles[0].panel_xywh[3], 200)

      const packOob = await execTool('evidence_view_pack', {
        views: [{ evidence_id: ev0, native_xywh: [1200, 700, 200, 200] }],
        reason: 'OOB bounds rejection check',
      }, { expectError: true })
      assert.ok(packOob.isError && packOob.text.includes('never silently clamped'))

      // 5. Overlap batch reuse + explicit redelivery (allow_duplicates: true)
      // At 25fps (40ms step), 0.2s ticks land on exact source frames: 1.0, 1.2, 1.4, 1.6, 1.8, 2.0
      const rs1 = await execTool('source_resample', { start: 1.0, end: 2.0, count: 6, reason: 'First interval pass' })
      assert.equal(rs1.value.images.length, 6)
      const rs2 = await execTool('source_resample', { start: 1.4, end: 2.4, count: 6, reason: 'Overlapping interval pass reusing 1.4..2.0s' })
      assert.equal(rs2.value.images.length, 2, 'Expected 1.4,1.6,1.8,2.0s reused (4) and only 2.2,2.4s newly attached (2)')
      assert.ok(rs2.value.envelope.includes('[REUSED]') && rs2.value.envelope.includes('4 reused prior reference(s)'))

      const rsForce = await execTool('source_resample', {
        start: 1.4,
        end: 2.4,
        count: 6,
        allow_duplicates: true,
        reason: 'Explicit context reload redelivery',
      })
      assert.equal(rsForce.value.images.length, 6, 'allow_duplicates=true must deliver all 6 frames')

      // Explicit targeted recheck via delivery_request always delivers by default
      const recheckDr = await execTool('delivery_request', { pts: [14400], reason: 'Active recheck redelivery check' })
      assert.equal(recheckDr.value.images.length, 1)
      assert.ok(recheckDr.value.envelope.includes('active_recheck'))

      // 6. observation_coverage multi-layer honest separation
      const cov = await execTool('observation_coverage', { start: 0, end: 29.96, zoom: 'windows' })
      assert.ok(cov.value.delivered_pts.unique_count >= 5)
      assert.ok(cov.value.delivered_pts.recheck_deliveries >= 3)
      assert.ok(Array.isArray(cov.value.sampling_gaps) && cov.value.sampling_gaps.length >= 1)
      assert.ok(Array.isArray(cov.value.roi_coverage) && cov.value.roi_coverage.length >= 5)
      assert.equal(cov.value.evidence_supported_summary.observation_basis, 'discrete_source_pts_only')

      report.checks = {
        observation_query_dims: oq.value.computed_scope.computed_dimensions,
        observation_query_uncomputed_dims: oq.value.computed_scope.uncomputed_dimensions,
        equidistant_strict_rejected: eqStrict.isError,
        equidistant_snaps: { after_pts: 40, before_pts: 0 },
        dynamic_unlocked: unlockCrop.value.newly_exposed_tools,
        pack1_parity: {
          mode: pack1Meta.mode,
          panels: pack1Meta.panel_count,
          tiles: pack1Meta.tile_count,
          bytes: pack1Meta.total_bytes,
          max_diff: pack1Meta.pixel_parity_max_diff,
          max_mae: pack1Meta.pixel_parity_max_mae,
          host_verified: pack1Meta.host_attachment_dimensions_verified,
        },
        pack2_scale2_tile_wh: pack2Meta.tiles[0].panel_xywh.slice(2),
        overlap_reuse: { rs1: rs1.value.images.length, rs2_new: rs2.value.images.length, force_redeliver: rsForce.value.images.length },
        recheck_delivery: recheckDr.value.images.length,
        coverage_summary: {
          unique_pts: cov.value.delivered_pts.unique_count,
          rechecks: cov.value.delivered_pts.recheck_deliveries,
          gaps: cov.value.sampling_gaps.length,
          rois: cov.value.roi_coverage.length,
          computed_dims: cov.value.computed_scope.computed_dimensions,
        },
      }
    } else if (config.mode === 'C_vfr_and_static_accept') {
      // VFR clip verification
      const openVfr = await execTool('video_open', { path: config.media.VFR })
      assert.equal(openVfr.value.visual_computation, 'uncomputed')
      await execTool('observation_goal', { goal: 'Verify VFR non-uniform PTS neighbor alignment and identical-pixel multi-PTS separation.' })
      const vfrStrict = await execTool('delivery_request', { pts: [250], reason: 'Asymmetric VFR neighbor check' }, { expectError: true })
      assert.ok(vfrStrict.isError && vfrStrict.text.includes('bilateral_candidates'))
      const vfrSnap = await execTool('delivery_request', { pts: [250], snap_mode: 'nearest', reason: 'VFR nearest align' })
      assert.equal(vfrSnap.value.images.length, 1)

      // Open static identical-pixel clip -> switch active source binding in same session!
      const openStatic = await execTool('video_open', { path: config.media.STATIC })
      assert.equal(openStatic.value.visual_computation, 'uncomputed')
      await execTool('observation_goal', { goal: 'Static clip identical pixels at distinct PTS check.' })
      const staticRs = await execTool('source_resample', {
        start: 0.0,
        end: 2.0,
        count: 3,
        reason: 'Distinct PTS with identical PNG pixels must all deliver',
      })
      assert.equal(staticRs.value.images.length, 3, 'Different timestamps with identical pixels must NOT be suppressed')
      assert.ok(staticRs.value.envelope.includes('identical pixels to'), 'Should note identical pixel sha at different PTS')

      const staticCov = await execTool('observation_coverage', { zoom: 'summary' })
      assert.ok(staticCov.value.delivered_pts.identical_pixel_different_pts_count >= 2)

      report.checks = {
        vfr_source_frames: openVfr.value.source_frames,
        vfr_strict_bilateral_hint: vfrStrict.text.slice(0, 220),
        vfr_snap_delivered_images: vfrSnap.value.images.length,
        static_distinct_pts_delivered: staticRs.value.images.length,
        static_identical_pixel_diff_pts_count: staticCov.value.delivered_pts.identical_pixel_different_pts_count,
      }
    } else if (config.mode === 'B_dynamic' || config.mode === 'C_static' || config.mode === 'C_dynamic_fallback') {
      const opened = await execTool('video_open', { path: config.media.M02 })
      assert.equal(opened.value.visual_computation, 'uncomputed')
      await execTool('observation_goal', { goal: `Preserve CR-08 regression behavior on ${config.mode}` })
      const oq = await execTool('observation_query', { goal: 'Check D2 bounded interval', start: 0, end: 5 })
      assert.deepEqual(oq.value.computed_scope.computed_dimensions, ['D2'])
      const deliv = await execTool('delivery_request', { pts: [14400], reason: 'Direct PTS sanity check' })
      assert.equal(deliv.value.images.length, 1)
      report.checks = {
        mode: config.mode,
        initial_tool_count: report.initial_surface.tool_count,
        oq_dims: oq.value.computed_scope.computed_dimensions,
        delivered: deliv.value.images.length,
      }
    }

    report.final_surface = snapshot()
    report.finish = 'passed'
    await writeFile(config.out, JSON.stringify(report, null, 2))
    return report
  }
}
