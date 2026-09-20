<template>
  <div class="card">
    <h3>Dependency graph</h3>
    <svg ref="svgRef" viewBox="0 0 560 380"></svg>
    <div class="legend">
      <span><i class="dot up"></i> healthy</span>
      <span><i class="dot blast"></i> blast radius</span>
      <span><i class="dot down"></i> down</span>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch, computed } from 'vue'
import * as d3 from 'd3'

const props = defineProps({
  nodes: { type: Array, default: () => [] },
  edges: { type: Array, default: () => [] },
  incidents: { type: Array, default: () => [] },
})

const svgRef = ref(null)
const width = 560
const height = 380
let simulation = null

const affected = computed(() => {
  const set = new Set()
  for (const inc of props.incidents) {
    if (inc.status !== 'open') continue
    set.add(inc.service_name)
    for (const n of inc.blast_radius || []) set.add(n)
  }
  return set
})

function colorFor(node) {
  if (node.status === 'down') return '#ef4444'
  if (affected.value.has(node.name)) return '#f59e0b'
  return '#22c55e'
}

function drag(sim) {
  function dragstarted(event, d) {
    if (!event.active) sim.alphaTarget(0.3).restart()
    d.fx = d.x
    d.fy = d.y
  }
  function dragged(event, d) {
    d.fx = event.x
    d.fy = event.y
  }
  function dragended(event, d) {
    if (!event.active) sim.alphaTarget(0)
    d.fx = null
    d.fy = null
  }
  return d3.drag().on('start', dragstarted).on('drag', dragged).on('end', dragended)
}

function render() {
  if (simulation) {
    simulation.stop()
    simulation = null
  }

  const svg = d3.select(svgRef.value)
  svg.selectAll('*').remove()

  const nodesData = props.nodes.map((n) => ({ ...n }))
  const linksData = props.edges.map((e) => ({ source: e.source, target: e.target }))
  if (!nodesData.length) return

  simulation = d3
    .forceSimulation(nodesData)
    .force('link', d3.forceLink(linksData).id((d) => d.name).distance(130))
    .force('charge', d3.forceManyBody().strength(-340))
    .force('center', d3.forceCenter(width / 2, height / 2))
    .force('collide', d3.forceCollide(48))

  svg
    .append('defs')
    .append('marker')
    .attr('id', 'ghost-arrow')
    .attr('viewBox', '0 -5 10 10')
    .attr('refX', 34)
    .attr('refY', 0)
    .attr('markerWidth', 6)
    .attr('markerHeight', 6)
    .attr('orient', 'auto')
    .append('path')
    .attr('d', 'M0,-5L10,0L0,5')
    .attr('fill', '#475569')

  const link = svg
    .append('g')
    .selectAll('line')
    .data(linksData)
    .join('line')
    .attr('stroke', '#475569')
    .attr('stroke-width', 2)
    .attr('marker-end', 'url(#ghost-arrow)')

  const node = svg.append('g').selectAll('g').data(nodesData).join('g').call(drag(simulation))

  node
    .append('circle')
    .attr('r', 26)
    .attr('fill', (d) => colorFor(d))
    .attr('stroke', '#0b1120')
    .attr('stroke-width', 2)
    .attr('class', (d) => (affected.value.has(d.name) && d.status !== 'down' ? 'pulse' : ''))

  node
    .append('text')
    .text((d) => d.name.replace('-service', ''))
    .attr('text-anchor', 'middle')
    .attr('dy', 42)
    .attr('fill', '#e2e8f0')
    .attr('font-size', 11)

  simulation.on('tick', () => {
    link
      .attr('x1', (d) => d.source.x)
      .attr('y1', (d) => d.source.y)
      .attr('x2', (d) => d.target.x)
      .attr('y2', (d) => d.target.y)
    node.attr('transform', (d) => `translate(${d.x},${d.y})`)
  })
}

onMounted(render)
onBeforeUnmount(() => simulation && simulation.stop())
watch(() => [props.nodes, props.edges, props.incidents], render, { deep: true })
</script>

<style scoped>
.card {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 16px;
}

svg {
  width: 100%;
  height: 380px;
}

.legend {
  display: flex;
  gap: 16px;
  margin-top: 8px;
  font-size: 12px;
  color: var(--muted);
}

.dot {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  margin-right: 4px;
}

.dot.up { background: var(--up); }
.dot.blast { background: var(--blast); }
.dot.down { background: var(--down); }

:deep(.pulse) {
  animation: ghost-pulse 1.2s infinite;
}

@keyframes ghost-pulse {
  0% { filter: drop-shadow(0 0 0px #f59e0b); }
  50% { filter: drop-shadow(0 0 9px #f59e0b); }
  100% { filter: drop-shadow(0 0 0px #f59e0b); }
}
</style>
