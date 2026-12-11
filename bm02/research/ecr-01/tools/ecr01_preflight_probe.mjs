// BM02-02 preflight probe: BM02-01's probe plus a post-activation surface check.
//
// The BM02-01 probe only snapshotted the INITIAL tool surface. VisuReach discovers
// capabilities dynamically (disclosureMode: dynamic), so the surface the model
// sees can legally grow during a run. Growth is expected; a leak into another
// product's tools or into a universal capability is not. This probe therefore
// snapshots the surface, triggers the product's own discovery path, snapshots
// again, and applies the same leak assertions to BOTH snapshots.
//
// It also proves the isolation holds at the moment a frame is actually
// delivered, since that is the point where a product could in principle expose
// extra machinery.

import { randomUUID } from 'node:crypto'
import { writeFile } from 'node:fs/promises'

export const name = 'ecr-01-preflight-probe'
export const inject = ['tools', 'agents', 'llm']

const FORBIDDEN_UNIVERSAL = [
  'bash', 'pwsh', 'read', 'write', 'edit', 'glob', 'grep',
  'web_search', 'web_fetch', 'subagent', 'subagent_fork', 'workflow', 'ralph',
  'task_start', 'task_end', 'job_list', 'job_output', 'skill', 'present',
  'plugin_manager', 'office_render', 'office_convert',
]

const VISUREACH_FORBIDDEN_IN_PEERS = ['video_storyboard', 'video_probe', 'video_index',
  'video_locate', 'video_zoom', 'video_subtitles', 'video_danmaku', 'video_help',
  'mcp__watch_skill__']

const OTHER_PRODUCT_TOOLS = {
  // ECR-01: A and B both mount the VisuReach row, so their forbidden-peer set is
  // the same as C's. The two conditions differ only in the observation prompt.
  A: VISUREACH_FORBIDDEN_IN_PEERS,
  B: VISUREACH_FORBIDDEN_IN_PEERS,
  C: VISUREACH_FORBIDDEN_IN_PEERS,
  P1: ['video_open', 'catalog_search', 'delivery_request', 'source_resample',
       'observation_query', 'observer_guide', 'observation_goal', 'observation_coverage',
       'evidence_list', 'requirement_query', 'requirement_expand', 'mcp__watch_skill__'],
  P2: ['video_open', 'catalog_search', 'delivery_request', 'source_resample',
       'observation_query', 'observer_guide', 'observation_goal', 'observation_coverage',
       'evidence_list', 'requirement_query', 'requirement_expand',
       'video_storyboard', 'video_probe', 'video_index', 'video_locate', 'video_zoom',
       'video_subtitles', 'video_danmaku', 'video_help'],
}

function leakCheck(condition, names) {
  const universal = names.filter((n) => FORBIDDEN_UNIVERSAL.includes(n))
  const prefixes = OTHER_PRODUCT_TOOLS[condition] || []
  const foreign = names.filter((n) => prefixes.some((p) => n === p || n.startsWith(p)))
  return { universal_leaked: universal, other_product_leaked: foreign, passed: !universal.length && !foreign.length }
}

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
      const text = (res?.content || []).filter((b) => b.type === 'text').map((b) => b.text).join('\n')
      return { isError: isErr, thrown, value: res?.value ?? null, text }
    }

    report.initial_surface = snapshot()
    report.capability_probes = {}
    report.discovery_events = []

    const recordSurface = (stage) => {
      const surf = snapshot()
      const check = leakCheck(config.condition, surf.tool_names)
      report.discovery_events.push({
        stage,
        tool_count: surf.tool_count,
        newly_exposed: surf.tool_names.filter((n) => !report.initial_surface.tool_names.includes(n)),
        leak_check: check,
      })
      return { surf, check }
    }

    if (config.condition === 'C' || config.condition === 'A' || config.condition === 'B') {
      const opened = await execTool('video_open', { path: config.videoPath })
      report.capability_probes.video_open = {
        source_frames: opened.value?.source_frames,
        catalog_frames: opened.value?.catalog_frames,
        visual_computation: opened.value?.visual_computation,
        time_base: opened.value?.time_base,
        width: opened.value?.width,
        height: opened.value?.height,
      }
      recordSurface('after_video_open')

      // Trigger the product's own progressive disclosure path.
      const guide = await execTool('observer_guide', { capability: 'scope_refinement' }, { expectError: true })
      report.capability_probes.observer_guide = {
        error: guide.isError,
        newly_exposed_hint: (guide.value?.newly_exposed_tools || []).slice(0, 20),
      }
      recordSurface('after_observer_guide')

      const goal = await execTool('observation_goal', {
        goal: 'preflight: confirm the observation task gate and native frame delivery are wired',
      })
      report.capability_probes.observation_goal = {
        recorded_chars: String(goal.value?.recorded ?? '').length,
      }
      const deliver = await execTool('delivery_request', {
        pts: [config.samplePts],
        reason: 'preflight: confirm native frame delivery is wired',
      })
      report.capability_probes.delivery_request = {
        delivered: deliver.value?.delivered ?? 0,
        first_image_width: deliver.value?.images?.[0]?.width ?? null,
        first_image_height: deliver.value?.images?.[0]?.height ?? null,
      }
      recordSurface('after_delivery_request')
    } else if (config.condition === 'P1') {
      const probed = await execTool('video_probe', { input: config.videoPath })
      report.capability_probes.video_probe = { ok: !probed.isError }
      recordSurface('after_video_probe')
      const dry = await execTool('video_storyboard', { input: config.videoPath, dryRun: true })
      report.capability_probes.video_storyboard_dry = { ok: !dry.isError }
      recordSurface('after_video_storyboard_dry')
    } else if (config.condition === 'P2') {
      const listed = await execTool('mcp__watch_skill__list_videos', {})
      report.capability_probes.list_videos = { ok: !listed.isError }
      recordSurface('after_list_videos')
      const watched = await execTool(
        'mcp__watch_skill__watch_video',
        { source: config.videoPath, background: false },
        { expectError: true },
      )
      report.capability_probes.watch_video = { error: watched.isError }
      recordSurface('after_watch_video')
    } else {
      throw new Error(`unknown condition ${config.condition}`)
    }

    report.final_surface = snapshot()
    const finalCheck = leakCheck(config.condition, report.final_surface.tool_names)

    // Every observed stage must be clean, not just the first one.
    const dirty = report.discovery_events.filter((e) => !e.leak_check.passed)
    report.isolation = {
      stages_checked: report.discovery_events.length,
      dirty_stages: dirty.map((e) => e.stage),
      final_check: finalCheck,
      tool_growth: report.final_surface.tool_count - report.initial_surface.tool_count,
      passed: dirty.length === 0 && finalCheck.passed,
      note: (
        'Growth of the tool surface during a run is permitted for dynamic disclosure; ' +
        'growth into universal capabilities or another product tool set is not.'
      ),
    }
    if (!report.isolation.passed) {
      throw new Error(`post-activation isolation violated: ${JSON.stringify(dirty)}`)
    }

    report.finish = 'passed'
    await writeFile(config.out, JSON.stringify(report, null, 2))
    return report
  }
}
