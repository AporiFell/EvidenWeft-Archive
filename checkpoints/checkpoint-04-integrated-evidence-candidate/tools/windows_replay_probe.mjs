import { randomUUID } from 'node:crypto'
import { readFile, readdir, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

export const name = 'bm01-so02-trace-replay-probe'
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

function replaceIds(obj, idMap) {
  if (typeof obj === 'string') {
    let s = obj
    for (const [k, v] of idMap.entries()) {
      if (s.includes(k)) s = s.split(k).join(v)
    }
    return s
  }
  if (Array.isArray(obj)) return obj.map((item) => replaceIds(item, idMap))
  if (obj && typeof obj === 'object') {
    return Object.fromEntries(Object.entries(obj).map(([k, v]) => [k, replaceIds(v, idMap)]))
  }
  return obj
}

function extractEvPairs(text) {
  const out = []
  const re = /pts=(-?\d+)[^\n]*?evidence_id=(ev-[a-f0-9]+)/g
  let m
  while ((m = re.exec(text || '')) !== null) {
    out.push([m[1], m[2]])
  }
  return out
}

export function apply(ctx, config) {
  let intercepted = 0
  const report = {
    task: config.task,
    arm: config.arm,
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
    throw new Error('BM01_NO_PAID_REPLAY: zero paid model calls')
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
    const stepsSpec = JSON.parse(await readFile(config.tracePath, 'utf8'))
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
    const idMap = new Map()
    const stepLogs = []
    let cumulativeWallMs = 0
    let firstOriginalFrameWallS = null
    let totalToolImages = 0
    const deliveredPts = []
    const deliveredImageShas = []

    for (let idx = 0; idx < stepsSpec.length; idx++) {
      const step = stepsSpec[idx]
      const mappedArgs = replaceIds(step.arguments, idMap)
      const t0 = performance.now()
      let res = null
      let thrown = null
      try {
        res = await ctx.tools.execute({
          name: step.name,
          arguments: mappedArgs,
          callId: randomUUID(),
          agent: actor,
          signal: new AbortController().signal,
        })
      } catch (err) {
        thrown = String(err?.message || err)
      }
      const dtMs = performance.now() - t0
      cumulativeWallMs += dtMs

      const isErr = Boolean(thrown) || Boolean(res?.isError)
      const val = res?.value ?? null
      const textBlocks = (res?.content || []).filter((b) => b.type === 'text').map((b) => b.text)
      const joinedText = textBlocks.join('\n')
      const imgCount = Array.isArray(val?.images) ? val.images.length : 0
      const derivedCount = val?.attachment ? 1 : 0

      if ((step.name === 'delivery_request' || step.name === 'source_resample') && imgCount > 0 && firstOriginalFrameWallS === null) {
        firstOriginalFrameWallS = Number((cumulativeWallMs / 1000).toFixed(4))
      }
      totalToolImages += imgCount + derivedCount
      for (const [ptsStr] of extractEvPairs(val?.envelope || joinedText)) {
        deliveredPts.push(Number(ptsStr))
      }

      // Strictly causal online ID mapping from this step's original result -> replay result
      const origText = step.original_result_text || ''
      const origEvByPts = new Map(extractEvPairs(origText))
      const newEvByPts = new Map(extractEvPairs(val?.envelope || joinedText))
      for (const [ptsStr, oldEv] of origEvByPts.entries()) {
        const newEv = newEvByPts.get(ptsStr)
        if (newEv && !idMap.has(oldEv)) idMap.set(oldEv, newEv)
      }
      if (step.original_result_ref && val?.result_ref && !idMap.has(step.original_result_ref)) {
        idMap.set(step.original_result_ref, val.result_ref)
      }
      if (step.original_revision_id && val?.revision_id && !idMap.has(step.original_revision_id)) {
        idMap.set(step.original_revision_id, val.revision_id)
      }
      if (step.name === 'evidence_crop' || step.name === 'evidence_view_pack') {
        try {
          const origMeta = JSON.parse(origText)
          const newMeta = val?.description ? JSON.parse(val.description) : {}
          if (origMeta?.derived_id && newMeta?.derived_id) idMap.set(origMeta.derived_id, newMeta.derived_id)
          if (Array.isArray(origMeta?.tiles) && Array.isArray(newMeta?.tiles)) {
            for (let t = 0; t < Math.min(origMeta.tiles.length, newMeta.tiles.length); t++) {
              if (origMeta.tiles[t]?.derived_id && newMeta.tiles[t]?.derived_id) {
                idMap.set(origMeta.tiles[t].derived_id, newMeta.tiles[t].derived_id)
              }
            }
          }
        } catch {
          // Non-JSON error output
        }
      }

      const entry = {
        idx,
        name: step.name,
        wall_s: Number((dtMs / 1000).toFixed(4)),
        isError: isErr,
        original_isError: Boolean(step.original_isError),
        images_delivered: imgCount,
        attachment_ids: [...(val?.images || []), ...(val?.attachment ? [val.attachment] : [])]
          .map(image => image.attachmentId ?? null),
        evidence_pts: extractEvPairs(val?.envelope || joinedText).map(([pts]) => Number(pts)),
        ...(typeof val?.result_ref === 'string' ? { result_ref: val.result_ref } : {}),
      }
      if (step.name === 'observation_query' && val && !isErr) {
        entry.observation_query = {
          mapped_dimensions: val.query_understanding?.mapped_dimensions,
          mapped_relations: val.query_understanding?.mapped_relations,
          demand_cache_hit: val.computed_scope?.demand_cache_hit,
          ranking_scope: val.computed_scope?.ranking_scope ?? null,
          parity_with_global_filtered: val.computed_scope?.parity_with_global_filtered ?? null,
          relation_spatial_scope: val.computed_scope?.relation_spatial_scope ?? null,
          candidates_total: val.candidates?.total_matching,
          candidate_pts: (val.candidates?.items || []).map((c) => c.pts),
          demand_coverage: val.computed_scope?.demand_coverage ?? null,
        }
      }
      if (isErr) {
        entry.error = (thrown || joinedText).slice(0, 240)
      }
      stepLogs.push(entry)
    }

    report.steps = stepLogs
    report.summary = {
      tool_calls: stepLogs.length,
      error_calls: stepLogs.filter((s) => s.isError).length,
      original_error_calls: stepLogs.filter((s) => s.original_isError).length,
      total_tool_wall_s: Number((cumulativeWallMs / 1000).toFixed(4)),
      first_original_frame_wall_s: firstOriginalFrameWallS,
      total_tool_images: totalToolImages,
      delivered_pts_count: deliveredPts.length,
      delivered_pts_first12: deliveredPts.slice(0, 12),
    }
    report.finish = 'passed'
    await writeFile(config.out, JSON.stringify(report, null, 2))
    return report
  }
}
