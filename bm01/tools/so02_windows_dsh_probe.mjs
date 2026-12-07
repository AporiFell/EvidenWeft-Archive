import assert from 'node:assert/strict'
import { randomUUID } from 'node:crypto'
import { readdir, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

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

    if (config.mode === 'C_so02_full_accept') {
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
      assert.ok(oq.value.uncomputed_scope.outside_roi_note.includes('uncomputed'))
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
      assert.ok(oqOob.isError && oqOob.text.includes('never clamped'))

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
