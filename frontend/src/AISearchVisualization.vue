<script setup>
import { computed, onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import { visualizeSearch } from './searchVisualizationApi'

const props = defineProps({
  request: { type: Object, required: true },
  startName: { type: String, default: '' },
  goalName: { type: String, default: '' }
})
const emit = defineEmits(['back'])
const algorithm = ref('state_aware_astar')
const loading = ref(false)
const error = ref('')
const result = ref(null)
const index = ref(0)
const speed = ref('1')
const fastForward = ref(false)
const expanded = shallowRef(new Set())
const rejected = shallowRef(new Set())
let timer = null
let eventCursor = 0
const BASE_TICK_MS = 120
const SPEED_BATCH = { '1': 1, '2': 2, '4': 4, '8': 8, '16': 16 }

const trace = computed(() => result.value?.trace || [])
const current = computed(() => trace.value[index.value] || null)
const stats = computed(() => result.value?.statistics || {})
const labels = {
  state_aware_astar: 'State-aware A*',
  astar: 'A*',
  ucs: 'Uniform Cost Search',
  greedy: 'Greedy Best-First'
}
const currentStation = computed(() => current.value?.station_id ?? current.value?.to_station ?? null)
const numberLabel = value => value == null || !Number.isFinite(Number(value)) ? 'N/A' : Number(value).toFixed(2)
const stationLabel = id => nodeNames.value.get(String(id)) || `#${id}`
const nodeNames = computed(() => {
  const map = new Map()
  for (const e of trace.value) {
    if (e.station_id != null && e.station_name) map.set(String(e.station_id), e.station_name)
    if (e.to_station != null && e.to_station_name) map.set(String(e.to_station), e.to_station_name)
  }
  for (const segment of result.value?.route?.segments || []) {
    if (segment.from_node != null && segment.from) map.set(String(segment.from_node), segment.from)
    if (segment.to_node != null && segment.to) map.set(String(segment.to_node), segment.to)
  }
  map.set(String(props.request.start), props.startName || map.get(String(props.request.start)) || `#${props.request.start}`)
  map.set(String(props.request.goal), props.goalName || map.get(String(props.request.goal)) || `#${props.request.goal}`)
  return map
})
const graph = computed(() => {
  const ids = new Set([String(props.request.start), String(props.request.goal)])
  const edges = new Map()
  for (const e of trace.value) {
    if (e.station_id != null) ids.add(String(e.station_id))
    if (e.from_station != null) ids.add(String(e.from_station))
    if (e.to_station != null) ids.add(String(e.to_station))
    if (e.from_station != null && e.to_station != null) {
      const key = `${e.from_station}:${e.to_station}:${e.connection_id ?? ''}`
      if (!edges.has(key)) edges.set(key, { from: String(e.from_station), to: String(e.to_station), connection: e.connection_id })
    }
  }
  for (const segment of result.value?.route?.segments || []) {
    if (segment.from_node != null) ids.add(String(segment.from_node))
    if (segment.to_node != null) ids.add(String(segment.to_node))
    if (segment.from_node != null && segment.to_node != null) {
      const key = `${segment.from_node}:${segment.to_node}:${segment.connection_id ?? ''}`
      if (!edges.has(key)) edges.set(key, { from: String(segment.from_node), to: String(segment.to_node), connection: segment.connection_id, final: true })
    }
  }
  for (const id of result.value?.route?.path || []) ids.add(String(id))
  const list = [...ids]
  const columns = Math.max(3, Math.ceil(Math.sqrt(list.length * 1.65)))
  const spacingX = 190, spacingY = 150, margin = 110
  const width = Math.max(1200, columns * spacingX + margin * 2)
  const rows = Math.ceil(list.length / columns)
  const height = Math.max(520, rows * spacingY + margin * 2)
  const nodes = list.map((id, i) => ({
    id, x: margin + (i % columns) * spacingX, y: margin + Math.floor(i / columns) * spacingY
  }))
  const positions = new Map(nodes.map(n => [n.id, n]))
  return { width, height, nodes, edges: [...edges.values()].map(e => ({ ...e, a: positions.get(e.from), b: positions.get(e.to) })).filter(e => e.a && e.b) }
})
// Viewport state is independent from trace playback: graph geometry is built once per result.
const viewport = ref(null)
let panPointer = null
const graphViewBox = computed(() => {
  const v = viewport.value
  return v ? `${v.x} ${v.y} ${v.w} ${v.h}` : `0 0 ${graph.value.width} ${graph.value.height}`
})
function fitGraph() { viewport.value = { x: 0, y: 0, w: graph.value.width, h: graph.value.height } }
function zoomGraph(factor, cx = null, cy = null) {
  const base = viewport.value || { x: 0, y: 0, w: graph.value.width, h: graph.value.height }
  const w = Math.max(graph.value.width * 0.12, Math.min(graph.value.width * 2.5, base.w * factor))
  const h = Math.max(graph.value.height * 0.12, Math.min(graph.value.height * 2.5, base.h * factor))
  const px = cx == null ? base.x + base.w / 2 : cx
  const py = cy == null ? base.y + base.h / 2 : cy
  const rx = (px - base.x) / base.w, ry = (py - base.y) / base.h
  viewport.value = { x: px - rx * w, y: py - ry * h, w, h }
}
function onGraphWheel(event) {
  event.preventDefault()
  const rect = event.currentTarget.getBoundingClientRect()
  const v = viewport.value || { x: 0, y: 0, w: graph.value.width, h: graph.value.height }
  const px = v.x + ((event.clientX - rect.left) / rect.width) * v.w
  const py = v.y + ((event.clientY - rect.top) / rect.height) * v.h
  zoomGraph(event.deltaY < 0 ? 0.82 : 1.22, px, py)
}
function onGraphPointerDown(event) {
  if (event.button !== 0) return
  panPointer = { id: event.pointerId, x: event.clientX, y: event.clientY, view: { ...(viewport.value || { x: 0, y: 0, w: graph.value.width, h: graph.value.height }) } }
  event.currentTarget.setPointerCapture(event.pointerId)
}
function onGraphPointerMove(event) {
  if (!panPointer || panPointer.id !== event.pointerId) return
  const rect = event.currentTarget.getBoundingClientRect()
  viewport.value = { ...panPointer.view, x: panPointer.view.x - (event.clientX-panPointer.x) * panPointer.view.w / rect.width, y: panPointer.view.y - (event.clientY-panPointer.y) * panPointer.view.h / rect.height }
}
function onGraphPointerUp(event) { if (panPointer?.id === event.pointerId) panPointer = null }
const algorithmExplanation = computed(() => ({
  state_aware_astar: 'State-aware A*: G هو التكلفة الموزونة المتراكمة، وH هو الحد الأدنى التقديري المتبقي المحسوب بواسطة الـ Backend، وF هي أولوية الحالة في قائمة البحث.',
  astar: 'A*: G هي التكلفة الفعلية المتراكمة، وH هو التقدير الإرشادي المتبقي، وF = G + H وفق القيم التي سجلها الـ Backend.',
  ucs: 'Uniform Cost Search: G هي التكلفة المتراكمة، وH = 0، وبالتالي F = G. القيم المعروضة مأخوذة من سجل البحث.',
  greedy: 'Greedy Best-First: يعتمد ترتيب الاختيار على القيمة الإرشادية التي سجلها الـ Backend. يتم عرض G وH وF فقط إذا كانت محسوبة وموجودة في الحدث؛ وإلا تظهر N/A.'
}[result.value?.algorithm || algorithm.value] || 'لا يوجد وصف متاح لهذه الخوارزمية.'))
const routeStops = computed(() => result.value?.route?.stops || [])
const routeSegments = computed(() => result.value?.route?.segments || [])
const routeTimeline = computed(() => {
  const stops = routeStops.value
  if (!stops.length) return []
  return stops.map((stop, i) => {
    const incoming = routeSegments.value[i - 1] || null
    const outgoing = routeSegments.value[i] || null
    const transfer = !!(incoming && outgoing && (incoming.mode_id !== outgoing.mode_id || incoming.line_id !== outgoing.line_id))
    return { id: stop.stop_id ?? stop.node_id ?? result.value.route.path?.[i] ?? i, name: stop.name || stationLabel(result.value.route.path?.[i]), kind: i === 0 ? 'start' : i === stops.length - 1 ? 'destination' : transfer ? 'transfer' : 'station', mode: outgoing?.mode || null }
  })
})
// Incremental trace state: never rescan the entire trace on every playback tick.
function applyEvent(event) {
  if (!event) return
  if (event.event === 'expand' || event.event === 'goal_reached') {
    const id = event.station_id
    if (id != null && !expanded.value.has(String(id))) expanded.value.add(String(id))
  }
  let rejectedId = null
  if (event.event === 'candidate_rejected') rejectedId = event.station_id
  else if (event.event === 'neighbor_skipped') rejectedId = event.to_station
  else if (event.event === 'neighbor_considered' && event.accepted === false) rejectedId = event.to_station
  if (rejectedId != null && !rejected.value.has(String(rejectedId))) rejected.value.add(String(rejectedId))
}
function rebuildState(targetIndex) {
  const nextExpanded = new Set()
  const nextRejected = new Set()
  for (let i = 0; i <= targetIndex && i < trace.value.length; i++) {
    const event = trace.value[i]
    if (event.event === 'expand' || event.event === 'goal_reached') {
      if (event.station_id != null) nextExpanded.add(String(event.station_id))
    }
    if (event.event === 'candidate_rejected' && event.station_id != null) nextRejected.add(String(event.station_id))
    if (event.event === 'neighbor_skipped' && event.to_station != null) nextRejected.add(String(event.to_station))
    if (event.event === 'neighbor_considered' && event.accepted === false && event.to_station != null) nextRejected.add(String(event.to_station))
  }
  expanded.value = nextExpanded
  rejected.value = nextRejected
  eventCursor = Math.min(targetIndex + 1, trace.value.length)
}
const finalNodes = computed(() => new Set((result.value?.route?.path || []).map(String)))
const edgeActive = edge => current.value && (
  (String(current.value.from_station) === edge.from && String(current.value.to_station) === edge.to) ||
  (String(current.value.station_id) === edge.to && current.value.event === 'expand')
)
function nodeClass(node) {
  if (node.id === String(props.request.start)) return 'start'
  if (node.id === String(props.request.goal) && result.value?.found) return 'goal'
  if (node.id === String(currentStation.value)) return 'active'
  if (rejected.value.has(node.id)) return 'rejected'
  if (finalNodes.value.has(node.id)) return 'final'
  if (expanded.value.has(node.id)) return 'expanded'
  return 'discovered'
}
function stopPlayback() { if (timer) clearInterval(timer); timer = null }
function pause() { stopPlayback(); fastForward.value = false }
function next() {
  pause()
  if (index.value < trace.value.length - 1) {
    index.value++
    applyEvent(trace.value[index.value])
    eventCursor = index.value + 1
  }
}
function previous() {
  pause()
  index.value = Math.max(0, index.value - 1)
  rebuildState(index.value)
}
function restart() {
  pause()
  index.value = 0
  expanded.value = new Set()
  rejected.value = new Set()
  eventCursor = trace.value.length ? 1 : 0
  if (trace.value.length) applyEvent(trace.value[0])
}
function advanceBatch(batchSize) {
  const end = Math.min(trace.value.length, eventCursor + batchSize)
  // Process every recorded event in order; only Vue's visual commit is batched.
  for (; eventCursor < end; eventCursor++) applyEvent(trace.value[eventCursor])
  if (end > 0) index.value = end - 1
  if (eventCursor >= trace.value.length) pause()
}
function skipToEnd() {
  pause()
  if (!trace.value.length) return
  rebuildState(trace.value.length - 1)
  index.value = trace.value.length - 1
}
function play() {
  if (!trace.value.length || timer) return
  if (index.value >= trace.value.length - 1) restart()
  const selected = fastForward.value ? '16' : speed.value
  if (selected === 'instant') { skipToEnd(); return }
  const batch = SPEED_BATCH[selected] || 1
  // Fixed cadence + N events per visual commit gives a true N-times throughput.
  timer = setInterval(() => advanceBatch(batch), BASE_TICK_MS)
}
function toggleFastForward() {
  if (fastForward.value) { fastForward.value = false; pause(); play(); return }
  fastForward.value = true
  pause()
  fastForward.value = true
  play()
}
async function load() {
  stopPlayback()
  loading.value = true
  error.value = ''
  result.value = null
  index.value = 0
  expanded.value = new Set()
  rejected.value = new Set()
  eventCursor = 0
  try {
    result.value = await visualizeSearch({
      ...props.request,
      algorithm: algorithm.value,
      max_trace_events: 5000
    })
    viewport.value = null
    // Prime the initial frame once; subsequent frames apply only newly reached events.
    if (trace.value.length) { applyEvent(trace.value[0]); eventCursor = 1 }
  } catch (e) {
    error.value = e.message || 'تعذر تحميل خطوات البحث.'
  } finally {
    loading.value = false
  }
}
watch(algorithm, () => { if (result.value) load() })
watch(speed, () => { if (timer) { pause(); play() } })
watch(() => props.request, () => load(), { deep: true })
onBeforeUnmount(stopPlayback)
load()
</script>

<template>
  <section class="ai-visual">
    <div class="ai-visual-head">
      <div>
        <span class="ai-eyebrow">WASALNI AI · SEARCH LAB</span>
        <h2>AI Search Visualization</h2>
        <p>شاهد خطوات البحث الفعلية التي سجلتها خوارزمية المسارات.</p>
      </div>
      <button class="ai-back" @click="emit('back')">← العودة للرحلة</button>
    </div>

    <div class="ai-info-grid">
      <article><small>Starting Station</small><b>{{ startName || `#${request.start}` }}</b></article>
      <article><small>Destination</small><b>{{ goalName || `#${request.goal}` }}</b></article>
      <article><small>Preference</small><b>{{ ({fastest:'أسرع رحلة',cheapest:'أقل تكلفة',balanced:'متوازن',minimum_transfers:'أقل تبديل',custom:'تخصيص'})[request.objective] || request.objective }}</b></article>
      <article class="ai-algorithm"><label>Search Algorithm</label><select v-model="algorithm" :disabled="loading" aria-label="Search Algorithm"><option v-for="(label,key) in labels" :key="key" :value="key">{{ label }}</option></select></article>
    </div>

    <div v-if="loading" class="ai-state"><span class="ai-spinner"></span><b>جاري تنفيذ البحث وتسجيل خطواته…</b></div>
    <div v-else-if="error" class="ai-state ai-error"><b>تعذر عرض البحث</b><p>{{ error }}</p><button @click="load">إعادة المحاولة</button></div>
    <template v-else-if="result">
      <div class="ai-summary" :class="result.found ? 'success' : 'no-route'">
        <b>{{ result.found ? 'تم العثور على مسار' : 'لم يتم العثور على مسار' }}</b>
        <span>{{ result.algorithm }} · {{ trace.length }} خطوة مسجلة</span>
        <span v-if="result.trace_metadata?.truncated">تنبيه: سجل الخطوات محدود إلى {{ result.trace_metadata.returned_events }} من أصل {{ result.trace_metadata.total_events }} حدثًا. العرض لا يمثل كامل البحث.</span>
        <span v-if="!trace.length">لم يرجع الـ Backend أي أحداث Trace لهذا البحث.</span>
      </div>

      <div class="ai-section-title"><div><span>01</span><h3>Search Graph Visualization</h3></div><small>مخطط مبني على المحطات والاتصالات الظاهرة في Search Trace والمسار النهائي فقط؛ ليس خريطة جغرافية.</small></div>
      <div class="ai-graph-wrap">
        <div class="ai-graph-toolbar"><button @click="zoomGraph(0.8)">＋ تكبير</button><button @click="zoomGraph(1.25)">－ تصغير</button><button @click="fitGraph">ملاءمة الشاشة</button><small>اسحب لتحريك الرسم · استخدم عجلة الفأرة للتكبير والتصغير</small></div>
        <svg v-if="trace.length" :viewBox="graphViewBox" role="img" aria-label="رسم حالات البحث والاتصالات المسجلة" @wheel="onGraphWheel" @pointerdown="onGraphPointerDown" @pointermove="onGraphPointerMove" @pointerup="onGraphPointerUp" @pointercancel="onGraphPointerUp">
          <g v-for="edge in graph.edges" :key="`${edge.from}-${edge.to}-${edge.connection}`">
            <line :x1="edge.a.x" :y1="edge.a.y" :x2="edge.b.x" :y2="edge.b.y" :class="['ai-edge', {'is-active':edgeActive(edge), 'is-final':edge.final || (finalNodes.has(edge.from)&&finalNodes.has(edge.to))}]" />
          </g>
          <g v-for="node in graph.nodes" :key="node.id" :transform="`translate(${node.x},${node.y})`" :class="['ai-node',nodeClass(node)]">
            <circle r="31"></circle><text y="5">{{ node.id }}</text><text class="node-name" y="52">{{ stationLabel(node.id).slice(0,25) }}</text>
          </g>
        </svg>
        <div v-else class="ai-empty">لا توجد خطوات مسجلة لرسم شبكة البحث.</div>
        <div class="ai-legend"><span class="start">البداية</span><span class="active">الحالة الحالية</span><span class="expanded">تم التوسيع</span><span class="rejected">مرفوضة / مستبعدة</span><span class="final">المسار النهائي</span></div>
      </div>

      <div class="ai-controls">
        <div class="ai-buttons">
          <button @click="play" :disabled="!trace.length || !!timer">▶ تشغيل</button>
          <button @click="pause" :disabled="!timer">Ⅱ إيقاف</button>
          <button @click="previous" :disabled="!index">السابق</button>
          <button @click="next" :disabled="index>=trace.length-1">التالي</button>
          <button @click="restart" :disabled="!trace.length">إعادة</button><button @click="skipToEnd" :disabled="!trace.length">تخطي للنهاية</button><button @click="toggleFastForward" :disabled="!trace.length">{{ fastForward ? 'إيقاف التسريع' : 'تقديم سريع' }}</button>
        </div>
        <label>سرعة العرض <select v-model="speed"><option value="1">1×</option><option value="2">2×</option><option value="4">4×</option><option value="8">8×</option><option value="16">16×</option><option value="instant">فوري</option></select></label>
        <div class="ai-progress"><span :style="{width: trace.length ? ((index+1)/trace.length*100)+'%' : '0%'}"></span></div>
        <small>الخطوة {{ trace.length ? index+1 : 0 }} من {{ trace.length }}</small>
      </div>

      <div class="ai-lower-grid">
        <section class="ai-card">
          <div class="ai-section-title"><div><span>02</span><h3>Algorithm Metrics</h3></div></div>
          <div class="ai-ghf">
            <article><small>G(n) · Actual Cost</small><b>{{ numberLabel(current?.g) }}</b></article>
            <article><small>H(n) · Estimated Cost</small><b>{{ numberLabel(current?.h) }}</b></article>
            <article><small>F(n) · Priority</small><b>{{ numberLabel(current?.f) }}</b></article>
          </div>
          <p class="ai-note">{{ algorithmExplanation }}</p>
        </section>
        <section class="ai-card">
          <div class="ai-section-title"><div><span>03</span><h3>Search Statistics</h3></div></div>
          <div class="ai-stats">
            <article><small>Expanded States</small><b>{{ stats.expanded_states ?? 'N/A' }}</b></article>
            <article><small>Generated States</small><b>{{ stats.generated_states ?? 'N/A' }}</b></article>
            <article><small>Search Time</small><b>{{ stats.search_time_ms == null ? 'N/A' : `${stats.search_time_ms} ms` }}</b></article>
            <article><small>Total Path Cost</small><b>{{ numberLabel(stats.path_cost) }}</b></article>
            <article><small>Transfers</small><b>{{ stats.transfers ?? 'N/A' }}</b></article>
            <article><small>Trace Events</small><b>{{ result.trace_metadata?.total_events ?? trace.length }}</b></article>
          </div>
        </section>
      </div>

      <section class="ai-card ai-decision">
        <div class="ai-section-title"><div><span>04</span><h3>Why Did AI Choose This Route?</h3></div></div>
        <div v-if="current">
          <b>{{ current.event || 'Search event' }}</b>
          <p>المحطة: {{ currentStation == null ? 'غير محددة في الحدث' : stationLabel(currentStation) }}</p>
          <p v-if="current.from_station != null && current.to_station != null">الاتصال الجاري فحصه: {{ stationLabel(current.from_station) }} ← {{ stationLabel(current.to_station) }}</p>
          <p v-if="current.reason">السبب المسجل: {{ current.reason }}</p>
          <p v-if="current.accepted != null">نتيجة تقييم الاتصال: {{ current.accepted ? 'تم قبوله' : 'لم يتم قبوله' }}</p>
        </div>
        <p v-else>لا يوجد حدث حالي لشرحه.</p>
        <section v-if="result.found && routeTimeline.length" class="ai-route-timeline">
          <h4>المسار النهائي</h4>
          <div class="ai-route-summary"><span>التكلفة: <b>{{ numberLabel(stats.path_cost) }}</b></span><span>التبديلات: <b>{{ stats.transfers ?? 'N/A' }}</b></span><span>المحطات: <b>{{ routeTimeline.length }}</b></span></div>
          <ol><li v-for="(stop,i) in routeTimeline" :key="`${stop.id}-${i}`" :class="stop.kind"><span class="route-dot"></span><div><b>{{ stop.name }}</b><small>{{ stop.kind==='start'?'محطة البداية':stop.kind==='destination'?'الوجهة':stop.kind==='transfer'?'محطة تبديل':'محطة وسيطة' }}</small></div></li></ol>
        </section>
      </section>
    </template>
  </section>
</template>
