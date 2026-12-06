import assert from 'node:assert/strict'
import { randomUUID } from 'node:crypto'
import { writeFile } from 'node:fs/promises'

export const name = 'bm01-post-r1-probe'
export const inject = ['tools', 'agents', 'llm']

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
    await Promise.race([
      appReady,
      new Promise((resolve) => setTimeout(resolve, 30000)),
    ])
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
    const execTool = async (toolName, args, expectError = false) => {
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
      const isErr = Boolean(thrown) || Boolean(res?.isError)
      if (!expectError && isErr) {
        throw new Error(`Unexpected failure in ${toolName}: ${thrown || JSON.stringify(res)}`)
      }
      const text = (res?.content || []).filter((b) => b.type === 'text').map((b) => b.text).join('\n')
      return { isError: isErr, thrown, value: res?.value ?? null, text }
    }

    report.initial_surface = snapshot()

    if (config.probeKind === 'contract_regression') {
      await execTool('video_open', { path: config.media.M02 })
      await execTool('observation_goal', { goal: 'Post-R1 deterministic contract regression.' })

      // 1. video_text_search on video without subtitle / audio
      const subRes = await execTool('video_text_search', { channel: 'subtitle', start: 0, end: 5 }, true)
      const asrRes = await execTool('video_text_search', { channel: 'asr', start: 0, end: 5 }, true)

      // 2. Delivery + valid crop + OOB crop
      const deliv = await execTool('delivery_request', { pts: [14400], reason: 'OCR and crop bounds test' })
      const evId = deliv.value?.images?.[0] ? deliv.text.match(/evidence_id=(ev-[a-f0-9]+)/)?.[1] : null
      assert.ok(evId, 'Missing evidence_id from delivery_request')

      const okCrop = await execTool('evidence_crop', {
        evidence_id: evId,
        native_xywh: [90, 180, 430, 140],
        scale: 1,
        reason: 'Valid crop around BADGE S-03',
      })
      const derivedId = okCrop.value?.description ? JSON.parse(okCrop.value.description).derived_id : null
      assert.ok(derivedId, 'Missing derived_id from valid crop')

      const oobCrop = await execTool('evidence_crop', {
        evidence_id: evId,
        native_xywh: [80, 430, 1120, 300],
        scale: 1,
        reason: 'Intentional OOB height test (730 > 720)',
      }, true)

      // 3. observation_record strict scope tests
      const obsMix = await execTool('observation_record', {
        action: 'create',
        kind: 'direct',
        claim_scope: 'visual',
        content: 'Mixed ev and derived under visual scope',
        evidence_ids: [evId, derivedId],
      }, true)
      const obsMeas = await execTool('observation_record', {
        action: 'create',
        kind: 'direct',
        claim_scope: 'measurement',
        content: 'Raw ev under measurement scope',
        evidence_ids: [evId],
      }, true)
      const obsRegionOk = await execTool('observation_record', {
        action: 'create',
        kind: 'direct',
        claim_scope: 'visual_region',
        content: 'Derived crop validly supports visual_region scope',
        evidence_ids: [derivedId],
      })

      // 4. frame_ocr Windows BCP-47 mapping & nonexistent language check
      const ocrEng = await execTool('frame_ocr', { pts: 14400, language: 'eng', query: 'E09' }, true)
      const ocrZh = await execTool('frame_ocr', { pts: 14400, language: 'chi_sim' }, true)
      const ocrMissing = await execTool('frame_ocr', { pts: 14400, language: 'zzz' }, true)

      // 5. amr_scope invalid upper bound & amr_refine array PTS
      const amrBad = await execTool('amr_scope', { bounds_pts: [0, 30000], level: 'time' }, true)
      const amrOk = await execTool('amr_scope', { bounds_pts: [0, 29960], level: 'time' })
      const refineBad = await execTool('amr_refine', {
        node_id: amrOk.value.amr.amr_node_id,
        mode: 'time',
        pts: [0, 14400, 29960],
        reason: 'Multi-PTS rejection check',
      }, true)

      report.contracts = {
        video_text_search_subtitle: { isError: subRes.isError, thrown: subRes.thrown, value: subRes.value, text: subRes.text.slice(0, 300) },
        video_text_search_asr: { isError: asrRes.isError, thrown: asrRes.thrown, value: asrRes.value, text: asrRes.text.slice(0, 300) },
        evidence_crop_oob: { isError: oobCrop.isError, thrown: oobCrop.thrown, text: oobCrop.text.slice(0, 400) },
        observation_record_mixed_visual: { isError: obsMix.isError, thrown: obsMix.thrown, text: obsMix.text.slice(0, 400) },
        observation_record_ev_measurement: { isError: obsMeas.isError, thrown: obsMeas.thrown, text: obsMeas.text.slice(0, 400) },
        observation_record_visual_region_ok: { isError: obsRegionOk.isError, revision_id: obsRegionOk.value?.revision_id },
        frame_ocr_eng: { isError: ocrEng.isError, value: ocrEng.value, text: ocrEng.text.slice(0, 400) },
        frame_ocr_chi_sim: { isError: ocrZh.isError, value: ocrZh.value, text: ocrZh.text.slice(0, 400) },
        frame_ocr_invalid_lang: { isError: ocrMissing.isError, value: ocrMissing.value, text: ocrMissing.text.slice(0, 400) },
        amr_scope_oob: { isError: amrBad.isError, thrown: amrBad.thrown, text: amrBad.text.slice(0, 400) },
        amr_refine_array: { isError: refineBad.isError, thrown: refineBad.thrown, text: refineBad.text.slice(0, 400) },
      }
    }

    if (config.probeKind === 'discovery') {
      await execTool('video_open', { path: config.media.M02 })
      await execTool('observation_goal', { goal: 'Verify capability discovery surface and PrediLoom connection.' })

      const guideRoot = await execTool('observer_guide', {})
      const steps = { root_overview: guideRoot.value, after_actions: [] }

      if (report.initial_surface.tool_names.includes('requirement_query')) {
        const plEmpty = await execTool('requirement_query', {})
        const plNeed = await execTool('requirement_query', {
          questions: [{ terms: ['local_change_detection', 'hierarchical_refinement'], operator: 'any', answer: 'yes' }],
          mode: 'progressive',
        })
        steps.prediloom_attr_count = plEmpty.value?.available_attributes?.length ?? 0
        steps.prediloom_need_match = {
          compatible_ids: (plNeed.value?.compatible || []).map((c) => ({
            id: c.id,
            capability_ids: c.capability_ids,
            tools: c.tools,
            activation: c.activation,
          })),
          bridge: plNeed.value?.capability_discovery_bridge,
        }
        // Expand PrediLoom-recommended capabilities via their exact activate_via guidance
        for (const opt of (plNeed.value?.compatible || []).filter((c) => c.activation?.status === 'on_demand')) {
          if (opt.id !== 'catalog_search' && opt.id !== 'amr_scope') continue
          const arg = opt.activation?.activate_via?.arguments || { capability: 'scope_refinement.amr_tree_query' }
          const exp = await execTool('observer_guide', arg)
          steps.after_actions.push({
            action: `observer_guide(${JSON.stringify(arg)})`,
            from_option: opt.id,
            disclosure_status: exp.value?.disclosure_status,
            newly_exposed_tools: exp.value?.newly_exposed_tools ?? [],
            surface: snapshot(),
          })
        }
      } else {
        // B condition: try requesting scope_refinement and try requesting requirement_query (must stay unavailable)
        const expScope = await execTool('observer_guide', { capability: 'scope_refinement' })
        const reqDisc = await execTool('observer_guide', { capability: 'overview.requirement_discovery' })
        steps.after_actions.push({
          action: 'observer_guide({capability:"scope_refinement"})',
          disclosure_status: expScope.value?.disclosure_status,
          newly_exposed_tools: expScope.value?.newly_exposed_tools ?? [],
          surface: snapshot(),
        })
        steps.b_requirement_discovery_status = reqDisc.value?.availability?.status
      }

      // Verify newly unlocked tool is actually executable when dynamic or static
      const surf = snapshot()
      if (surf.tool_names.includes('amr_scope')) {
        const amrCall = await execTool('amr_scope', { bounds_pts: [0, 29960], level: 'time' })
        steps.amr_executable = !amrCall.isError
      }
      report.discovery = steps
      report.final_surface = surf
    }

    report.finish = 'passed'
    await writeFile(config.out, JSON.stringify(report, null, 2))
    return report
  }
}
