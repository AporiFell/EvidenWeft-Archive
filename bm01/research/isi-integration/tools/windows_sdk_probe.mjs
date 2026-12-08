import assert from 'node:assert/strict'
import { randomUUID } from 'node:crypto'
import { mkdir, readFile, readdir, rm, writeFile } from 'node:fs/promises'
import { dirname, join } from 'node:path'

export const name = 'bm01-so02-windows-probe'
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
      return { isError: isErr, thrown, value: res?.value ?? null, text,
        images: (res?.content || []).filter((block) => block.type === 'image').length }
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

    if (config.mode === 'C_isi_contract') {
      const opened = await execTool('video_open', { path: config.media.ISI_VFR })
      assert.equal(opened.value.visual_computation, 'uncomputed')
      assert.equal(opened.images, 0)
      assert.equal((await listFiles(config.cacheDir)).filter(f => /\.(png|pak|zlib)$|complete\.json$/.test(f)).length, 0)
      await execTool('observation_goal', { goal: 'Verify the candidate evidence and demand contract' })
      const empty = await execTool('observation_query', { goal: 'spatial relation', dimensions: [], relations: [] })
      assert.equal(empty.value.candidates.status, 'not_requested')
      assert.equal(empty.value.query_understanding.dimension_selection, 'explicit')
      assert.equal(empty.value.query_understanding.relation_selection, 'explicit')
      const cold = await execTool('observation_query', { dimensions: ['D2'], lookup_only: true })
      assert.equal(cold.value.candidates.status, 'uncomputed')
      assert.equal(cold.value.computed_scope.actual_computed_region_native_xywh, null)
      const disabled = await execTool('observation_query', { dimensions: ['D5'], relations: ['R1'] })
      assert.equal(disabled.value.computed_scope.measurements.dimensions.D5.status, 'disabled')
      assert.equal(disabled.value.computed_scope.measurements.relations.R1.status, 'disabled')
      const gap = await execTool('observation_query', { dimensions: ['D2'], bounds_pts: [5400, 5400] })
      assert.equal(gap.value.candidates.status, 'no_source_pts')
      assert.equal(gap.value.computed_scope.actual_computed_region_native_xywh, null)
      for (const args of [{ bounds_pts: [3] }, { dimensions: ['D7'] }, { roi: [0, 0, 641, 1] },
        { known_pts: [6, '7'] }, { ranking_scope: 'unknown' }]) {
        const invalid = await execTool('observation_query', args, { expectError: true })
        assert.ok(invalid.isError)
      }
      assert.equal((await listFiles(config.cacheDir)).filter(f => /complete\.json$/.test(f)).length, 0)

      const global = await execTool('observation_query', { dimensions: ['D1'], relations: [],
        ranking_scope: 'global_filtered', page_size: 24 })
      assert.deepEqual(global.value.computed_scope.actual_computed_region_native_xywh, [0, 0, 640, 360])
      const pair = global.value.candidates.items.find(row => row.regions_analysis_xywh.length >= 2)
      assert.ok(pair, 'The two-region control must have two separate candidates')
      const [inside, outside] = pair.regions_analysis_xywh
      const roi = inside.map(x => 2 * x)
      const local = await execTool('observation_query', { dimensions: ['D1'], relations: [],
        ranking_scope: 'global_filtered', roi, bounds_pts: [pair.pts, pair.pts] })
      assert.ok(local.value.candidates.items.length)
      assert.ok(local.value.candidates.items.every(row => row.regions_analysis_xywh.every(box =>
        JSON.stringify(box) !== JSON.stringify(outside))))
      const target = local.value.candidates.items[0]
      assert.equal(target.original.status, 'not_delivered')
      assert.ok(target.source_address.comparison_pts.length && target.source_address.evidence_roots.length)

      for (const tool of ['amr_scope', 'claim_verify', 'relation_figure2', 'compare_object_views']) {
        const guide = await execTool('observer_guide', { tool })
        assert.ok((guide.value.newly_exposed_tools ?? []).includes(tool), `${tool} must activate dynamically`)
      }
      const amr = await execTool('amr_scope', { bounds_pts: target.source_address.amr_bounds_pts,
        roi: target.regions_native_xywh[0], level: 'nested' })
      assert.deepEqual(amr.value.amr.bounds_pts, target.source_address.amr_bounds_pts)
      const original = await execTool('delivery_request', { pts: [target.pts], reason: 'Verify the exact source candidate' })
      assert.equal(original.value.images.length, 1)
      const after = await execTool('observation_query', { dimensions: ['D1'], relations: [], bounds_pts: [target.pts, target.pts] })
      const receipt = after.value.candidates.items[0].original
      assert.equal(receipt.status, 'delivered')
      assert.match(receipt.png_sha256, /^[a-f0-9]{64}$/)
      assert.match(receipt.attachment_sha256, /^[a-f0-9]{64}$/)
      const verified = await execTool('claim_verify', { evidence_ids: [receipt.evidence_id] })
      assert.equal(verified.value.items[0].integrity, 'verified')
      assert.equal(verified.value.items[0].redecoded_sha256, receipt.png_sha256)
      const other = target.source_address.comparison_pts[0]
      const figure = await execTool('relation_figure2', { pts: target.pts, incremental: true,
        context_pts: [other], regions_native: target.regions_native_xywh })
      assert.equal(figure.value.index_layer, 'session_incremental')
      const rect = target.regions_native_xywh[0]
      const compared = await execTool('compare_object_views', { mode: 'ab',
        reference_a: { pts: 2000, native_xywh: rect }, reference_b: { pts: target.pts, native_xywh: rect },
        samples: [{ pts: other, native_xywh: rect }] })
      assert.equal(compared.value.status, 'completed')
      const source = JSON.parse(await readFile(config.media.ISI_SOURCES, 'utf8'))
      const allPts = source.vfr.clock_s.map(sec => Math.round(sec * 1000))
      const zero = await execTool('observation_query', { dimensions: ['D1'], relations: [], known_pts: allPts })
      assert.equal(zero.value.candidates.status, 'zero_candidates')

      await execTool('catalog_search', { dimension: 'D2' })
      const motion = (await listFiles(config.cacheDir)).filter(f => /-motion\.zlib$/.test(f))
      assert.equal(motion.length, 1, 'Default candidate must persist the shared motion feature')
      await writeFile(motion[0], 'injected corruption')
      await execTool('catalog_search', { dimension: 'D4' })
      const featureReceipts = (await listFiles(config.cacheDir)).filter(f => /window-features\.json$/.test(f))
      const featureRows = (await Promise.all(featureReceipts.map(async f => JSON.parse(await readFile(f, 'utf8'))))).flat()
      assert.ok(featureRows.some(row => row.feature === 'motion' && row.status === 'recovered'))
      await execTool('observer_guide', { tool: 'change_triggers' })
      const projected = await execTool('change_triggers', { start: 5.4, end: 5.4, page_size: 2 })
      const resultFiles = (await listFiles(config.cacheDir)).filter(f => f.endsWith(`${projected.value.result_ref}.json`))
      assert.equal(resultFiles.length, 1)
      const triggerData = JSON.parse(await readFile(resultFiles[0], 'utf8')).data
      const crossings = triggerData.candidates.filter(c => c.observation_a.t < 5.4 && c.observation_c.t > 5.4)
      assert.ok(crossings.length, 'A frame-free point window must retain crossing endpoint pairs')
      const analysisPngs = (await listFiles(config.cacheDir)).filter(f => /[\\/]analysis[\\/].*\.png$/.test(f))
      assert.ok(analysisPngs.length > 0 && analysisPngs.length < source.vfr.count,
        'A narrow trigger should materialize only needed analysis PNGs')
      report.checks = { empty: empty.value.candidates.status, disabled: true, no_source_pts: true,
        invalid_rejected_before_compute: true, roi_outside_filtered: true, amr: true, original_verified: true,
        native_png_sha256: receipt.png_sha256, attachment_sha256: receipt.attachment_sha256,
        figure2: true, compare_ab: true, zero_candidates: true, corrupted_motion_recovered: true,
        frame_free_trigger_crossings: crossings.length, narrow_analysis_pngs: analysisPngs.length }
    } else if (config.mode === 'C_isi_fallback') {
      assert.equal(report.initial_surface.tool_count, 42)
      const opened = await execTool('video_open', { path: config.media.ISI_STATIC })
      assert.equal(opened.value.visual_computation, 'uncomputed')
      await execTool('observation_goal', { goal: 'Verify a static fallback can be rechecked' })
      const triggers = await execTool('change_triggers', {})
      const store = async ref => {
        const files = (await listFiles(config.cacheDir)).filter(f => f.endsWith(`${ref}.json`))
        assert.equal(files.length, 1)
        return JSON.parse(await readFile(files[0], 'utf8')).data
      }
      const triggerData = await store(triggers.value.result_ref)
      const fallback = triggerData.candidates[0]
      assert.equal(fallback.trigger_kind, 'no_frozen_visual_trigger')
      const recheck = await execTool('change_recheck', { trigger_result_ref: triggers.value.result_ref,
        trigger_id: fallback.id, start: 4, end: 8, fps: 5 })
      const data = await store(recheck.value.result_ref)
      assert.equal(data.recheck.result, 'remains_unknown')
      assert.ok(data.actual_source_pts.length)
      report.checks = { fallback_recheck: data.recheck.result, source_pts: data.actual_source_pts.length }
    } else if (config.mode === 'C_isi_write_failure') {
      const opened = await execTool('video_open', { path: config.media.ISI_VFR })
      assert.equal(opened.value.visual_computation, 'uncomputed')
      const manifests = (await listFiles(config.cacheDir)).filter(f =>
        /[\\/]observer-index-v5[\\/]v2-source-[^\\/]+[\\/]manifest\.json$/.test(f))
      assert.equal(manifests.length, 1)
      const units = join(dirname(manifests[0]), 'computation-units')
      await mkdir(units, { recursive: true })
      const blocker = join(units, 'features')
      await writeFile(blocker, 'injected filesystem write failure')
      const failed = await execTool('catalog_search', { dimension: 'D2' }, { expectError: true })
      assert.ok(failed.isError && /FileExistsError|NotADirectoryError/.test(failed.text))
      assert.equal((await listFiles(config.cacheDir)).filter(f => /complete\.json$/.test(f)).length, 0)
      await rm(blocker)
      const recovered = await execTool('catalog_search', { dimension: 'D2' })
      assert.ok(!recovered.isError)
      const featureFiles = (await listFiles(config.cacheDir)).filter(f => /-motion\.zlib$/.test(f))
      assert.equal(featureFiles.length, 1)
      report.checks = { write_failure_observed: true, incomplete_request_not_published: true, retry_computed: true }
    } else if (config.mode === 'C_so02_full_accept') {
      const opened = await execTool('video_open', { path: config.media.M02 })
      assert.equal(opened.value.visual_computation, 'uncomputed')
      assert.equal(opened.value.source_frames, 750)
      assert.ok(report.initial_surface.tool_names.includes('observation_query'), 'observation_query should be active in initial C core')
      const filesAfterOpen = await listFiles(config.cacheDir)
      assert.equal(filesAfterOpen.filter((f) => /\.(png|raw|pak|zlib)$|routes\.json$|complete\.json$/.test(f)).length, 0)

      // 1a. observation_query: bounded ROI spatial demand execution + scope separation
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
      assert.deepEqual(oq.value.computed_scope.full_frame_computed_dimensions, [])
      assert.equal(oq.value.computed_scope.roi_scoped_computations.length, 1)
      assert.deepEqual(oq.value.computed_scope.output_roi_native_xywh, [80, 160, 460, 200])
      assert.ok(Array.isArray(oq.value.computed_scope.actual_computed_region_native_xywh))
      assert.ok(oq.value.computed_scope.support_neighborhood_px >= 32)
      assert.equal(oq.value.computed_scope.ranking_scope, 'roi_local')
      assert.equal(oq.value.computed_scope.parity_with_global_filtered, false)
      assert.ok(oq.value.computed_scope.global_shared_context.includes('full_frame_phase_registration'))
      assert.ok(oq.value.computed_scope.global_shared_context.includes('global_area_denominator'))
      assert.equal(oq.value.computed_scope.measurements.dimensions.D2.spatial_domain, 'local')
      assert.equal(oq.value.computed_scope.demand_coverage.catalogue.outside_roi, 'uncomputed')
      assert.ok(oq.value.uncomputed_scope.outside_roi_note.includes('guarded ROI'))
      assert.ok(oq.value.computed_scope.uncomputed_dimensions.includes('D1'))
      assert.ok(oq.value.computed_scope.uncomputed_dimensions.includes('D6'))
      assert.ok(oq.value.boundary_note.includes('NEVER mean non-existence'))
      assert.ok(Array.isArray(oq.value.further_investigation) && oq.value.further_investigation.length >= 4)

      // 1b. Overlapping ROI query on same interval reuses decoded rasters & global registration (0 new decodes!)
      const oqOverlap = await execTool('observation_query', {
        goal: 'Inspect overlapping ROI subset',
        intent: 'change_screen',
        start: 12.0,
        end: 16.0,
        roi: [200, 180, 300, 160],
      })
      assert.equal(oqOverlap.value.status, 'completed')
      assert.equal(oqOverlap.value.computed_scope.demand_cache_hit, false)
      assert.equal(oqOverlap.value.computed_scope.demand_coverage.catalogue.computation.raster_emitted_by_decoder ?? 0, 0)
      assert.ok((oqOverlap.value.computed_scope.demand_coverage.catalogue.computation.registration_cache_hits ?? 0) > 0)
      assert.equal(oqOverlap.value.computed_scope.roi_scoped_computations.length, 2)

      // 1c. Global-filtered explicit preservation & strict OOB ROI error
      const oqGlobal = await execTool('observation_query', {
        goal: 'Global filtered check',
        start: 12.0,
        end: 16.0,
        roi: [80, 160, 460, 200],
        ranking_scope: 'global_filtered',
      })
      assert.equal(oqGlobal.value.computed_scope.ranking_scope, 'global_filtered')
      assert.equal(oqGlobal.value.computed_scope.parity_with_global_filtered, true)
      assert.ok(oqGlobal.value.computed_scope.full_frame_computed_dimensions.includes('D2'))

      const oqOob = await execTool('observation_query', {
        goal: 'OOB ROI rejection check',
        start: 0,
        end: 2,
        roi: [1200, 700, 200, 200],
      }, { expectError: true })
      assert.ok(oqOob.isError && oqOob.text.includes('roi must be integer') && oqOob.text.includes('inside'))

      // 1d. Explicit relation request must NEVER silently omit R0/R1/R3/R4
      const oqRels = await execTool('observation_query', {
        goal: 'Explicitly evaluate all pairwise relations including R1',
        start: 12.0,
        end: 15.0,
        roi: [80, 160, 460, 200],
        relations: ['R0', 'R1', 'R3', 'R4'],
      })
      assert.deepEqual(oqRels.value.query_understanding.mapped_relations, ['R0', 'R1', 'R3', 'R4'])
      for (const rel of ['R0', 'R1', 'R3', 'R4']) {
        assert.ok(oqRels.value.computed_scope.computed_relations.includes(rel), `Missing explicit relation ${rel}`)
      }
      assert.equal(oqRels.value.computed_scope.relation_spatial_scope, 'full_frame_global')
      assert.ok(oqRels.value.relation_candidates && typeof oqRels.value.relation_candidates.total_in_window_by_channel === 'object')

      await execTool('observation_goal', { goal: 'SO-02 deterministic Stage 1 acceptance verification.' })

      // 2. delivery_request strict equidistant bilateral tie + explicit snap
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

      await execTool('observer_guide', { capability: 'observation_ledger' })

      // 4. Compare all 3 crop modes + provenance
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
      assert.equal(pack1Meta.pixel_parity_max_diff, 0)
      assert.equal(pack1Meta.pixel_parity_max_mae, 0)
      assert.equal(pack1Meta.host_attachment_dimensions_verified, true)
      const tileId0 = pack1Meta.tiles[0].derived_id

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

      // 5. Overlap batch reuse + explicit redelivery
      const rs1 = await execTool('source_resample', { start: 1.0, end: 2.0, count: 6, reason: 'First interval pass' })
      assert.equal(rs1.value.images.length, 6)
      const rs2 = await execTool('source_resample', { start: 1.4, end: 2.4, count: 6, reason: 'Overlapping interval pass reusing 1.4..2.0s' })
      assert.equal(rs2.value.images.length, 2)
      const rsForce = await execTool('source_resample', {
        start: 1.4,
        end: 2.4,
        count: 6,
        allow_duplicates: true,
        reason: 'Explicit context reload redelivery',
      })
      assert.equal(rsForce.value.images.length, 6)

      const cov = await execTool('observation_coverage', { start: 0, end: 29.96, zoom: 'windows' })
      assert.ok(cov.value.delivered_pts.unique_count >= 5)

      report.checks = {
        observation_query_dims: oq.value.computed_scope.computed_dimensions,
        oq_ranking_scope: oq.value.computed_scope.ranking_scope,
        oq_actual_region_native: oq.value.computed_scope.actual_computed_region_native_xywh,
        oq_support_neighborhood_px: oq.value.computed_scope.support_neighborhood_px,
        oq_overlap_decodes: oqOverlap.value.computed_scope.demand_coverage.catalogue.computation.raster_emitted_by_decoder ?? 0,
        oq_overlap_reg_hits: oqOverlap.value.computed_scope.demand_coverage.catalogue.computation.registration_cache_hits ?? 0,
        oq_global_filtered_parity: oqGlobal.value.computed_scope.parity_with_global_filtered,
        oq_relations_executed: oqRels.value.computed_scope.computed_relations,
        oq_oob_rejected: oqOob.isError,
        dynamic_unlocked: unlockCrop.value.newly_exposed_tools,
        pack1_parity_max_diff: pack1Meta.pixel_parity_max_diff,
        pack1_host_verified: pack1Meta.host_attachment_dimensions_verified,
      }
    } else if (config.mode === 'C_vfr_and_static_accept') {
      const openVfr = await execTool('video_open', { path: config.media.VFR })
      assert.equal(openVfr.value.visual_computation, 'uncomputed')
      await execTool('observation_goal', { goal: 'Verify VFR non-uniform PTS neighbor alignment and identical-pixel multi-PTS separation.' })
      const vfrStrict = await execTool('delivery_request', { pts: [250], reason: 'Asymmetric VFR neighbor check' }, { expectError: true })
      assert.ok(vfrStrict.isError && vfrStrict.text.includes('bilateral_candidates'))
      const vfrSnap = await execTool('delivery_request', { pts: [250], snap_mode: 'nearest', reason: 'VFR nearest align' })
      assert.equal(vfrSnap.value.images.length, 1)

      const openStatic = await execTool('video_open', { path: config.media.STATIC })
      assert.equal(openStatic.value.visual_computation, 'uncomputed')
      await execTool('observation_goal', { goal: 'Static clip identical pixels at distinct PTS check.' })
      const staticRs = await execTool('source_resample', {
        start: 0.0,
        end: 2.0,
        count: 3,
        reason: 'Distinct PTS with identical PNG pixels must all deliver',
      })
      assert.equal(staticRs.value.images.length, 3)
      const staticCov = await execTool('observation_coverage', { zoom: 'summary' })
      assert.ok(staticCov.value.delivered_pts.identical_pixel_different_pts_count >= 2)
      report.checks = {
        vfr_source_frames: openVfr.value.source_frames,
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
