// Zero-paid preflight probe for BM02-01.
//
// Boots inside one run's composed profile, creates the observation Agent with
// the frozen route, and:
//   1. intercepts every provider call so no paid request can leave the process;
//   2. snapshots the exact model-facing tool surface the observer would see;
//   3. exercises read-only capability handles that prove which product is mounted.
//
// The report is written to `config.out` as JSON and is the primary evidence for
// PLUGIN_ISOLATION_REPORT.md.

import { randomUUID } from 'node:crypto'
import { writeFile } from 'node:fs/promises'

export const name = 'bm02-preflight-probe'
export const inject = ['tools', 'agents', 'llm']

export function apply(ctx, config) {
  let intercepted = 0
  const report = {
    task_id: config.taskId,
    condition: config.condition,
    product: config.product,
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
    throw new Error('BM02_NO_PAID_PREFLIGHT: zero paid model calls')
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
        provider: config.route.provider,
        model: config.route.model,
        reasoningEffort: config.route.reasoningEffort,
        maxTokens: config.route.maxTokens,
      },
    })
    const actor = handle.agent

    const snapshot = () => {
      const schemas = ctx.tools.schemas(actor)
      return {
        tool_count: schemas.length,
        tool_names: schemas.map((x) => x.name).sort(),
        schema_bytes: Buffer.byteLength(JSON.stringify(schemas), 'utf8'),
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
      const text = (res?.content || [])
        .filter((b) => b.type === 'text')
        .map((b) => b.text)
        .join('\n')
      return { isError: isErr, thrown, value: res?.value ?? null, text }
    }

    report.initial_surface = snapshot()
    report.capability_probes = {}

    if (config.condition === 'C') {
      // VisuReach: prove the EvidenWeft-backed indexer is bound and that
      // video_open performs no visual computation by default.
      const opened = await execTool('video_open', { path: config.videoPath })
      report.capability_probes.video_open = {
        source_frames: opened.value?.source_frames,
        catalog_frames: opened.value?.catalog_frames,
        visual_computation: opened.value?.visual_computation,
        time_base: opened.value?.time_base,
        width: opened.value?.width,
        height: opened.value?.height,
      }
      // The product's purpose gate requires an open observation task before any
      // frame can be delivered. Opening one is part of the frozen contract.
      const goal = await execTool('observation_goal', {
        goal: 'preflight: confirm the observation task gate and native frame delivery are wired',
      })
      report.capability_probes.observation_goal = {
        recorded_chars: String(goal.value?.recorded ?? '').length,
      }
      // A native frame must come back through the attachment plane.
      const deliver = await execTool('delivery_request', {
        pts: [config.samplePts],
        reason: 'preflight: confirm native frame delivery is wired',
      })
      report.capability_probes.delivery_request = {
        delivered: deliver.value?.delivered ?? 0,
        first_image_width: deliver.value?.images?.[0]?.width ?? null,
        first_image_height: deliver.value?.images?.[0]?.height ?? null,
      }
    } else if (config.condition === 'P1') {
      // Storyboard: probe + dry-run storyboard plan, no image generation cost.
      const probed = await execTool('video_probe', { input: config.videoPath })
      report.capability_probes.video_probe = { ok: !probed.isError }
      const dry = await execTool('video_storyboard', {
        input: config.videoPath,
        dryRun: true,
      })
      report.capability_probes.video_storyboard_dry = { ok: !dry.isError }
    } else if (config.condition === 'P2') {
      // Watch-skill: the pure-visual wrapper must expose exactly its allowlist.
      const listed = await execTool('mcp__watch_skill__list_videos', {})
      report.capability_probes.list_videos = { ok: !listed.isError }
    } else {
      throw new Error(`unknown condition ${config.condition}`)
    }

    report.final_surface = snapshot()

    // Hard isolation assertions, evaluated here so a mis-composed profile can
    // never reach a paid run.
    const names = report.initial_surface.tool_names
    const forbiddenUniversal = [
      'bash', 'pwsh', 'read', 'write', 'edit', 'glob', 'grep',
      'web_search', 'web_fetch', 'subagent', 'subagent_fork', 'workflow', 'ralph',
      'task_start', 'task_end', 'job_list', 'job_output', 'skill', 'present',
      'plugin_manager', 'office_render', 'office_convert',
    ]
    const leakedUniversal = names.filter((n) => forbiddenUniversal.includes(n))
    if (leakedUniversal.length) {
      throw new Error(`forbidden universal tools leaked: ${leakedUniversal.join(',')}`)
    }

    const otherProducts = {
      C: ['video_storyboard', 'video_probe', 'mcp__watch_skill__'],
      P1: ['video_open', 'catalog_search', 'delivery_request', 'source_resample', 'mcp__watch_skill__'],
      P2: ['video_open', 'catalog_search', 'delivery_request', 'source_resample', 'video_storyboard', 'video_probe'],
    }
    const leakedProducts = names.filter((n) =>
      (otherProducts[config.condition] || []).some((p) => n === p || n.startsWith(p)),
    )
    if (leakedProducts.length) {
      throw new Error(`another product's tools leaked: ${leakedProducts.join(',')}`)
    }
    report.isolation = {
      forbidden_universal_leaked: leakedUniversal,
      other_product_tools_leaked: leakedProducts,
      passed: true,
    }

    report.finish = 'passed'
    await writeFile(config.out, JSON.stringify(report, null, 2))
    return report
  }
}
