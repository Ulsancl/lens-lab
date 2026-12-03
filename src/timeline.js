import { FOCUS_RADIUS_MM, RUN_SECONDS, timelineEvents, timelineSample } from './timeline-model.js';
import './timeline.css';

const names = { real: '실상', infinity: '평행광', virtual: '허상' };
const format = (value, digits = 2) => value.toLocaleString('ko-KR', { minimumFractionDigits: digits, maximumFractionDigits: digits });
const readouts = [
  ['물체 거리', 'mm', 'copper', sample => sample.config.objectDistanceMm],
  ['스크린 거리', 'mm', 'blue', sample => sample.config.screenDistanceMm],
  ['조리개 지름', 'mm', 'gold', sample => sample.config.apertureDiameterMm],
  ['점 흐림 반지름', 'mm', 'mint', sample => sample.solution.screen.blurRadiusMm],
  ['상대 포집 광량', '×', 'violet', sample => sample.solution.light.collectedRelative],
];
const svgNS = 'http://www.w3.org/2000/svg';
function svg(parent, name, attributes, text) {
  const node = document.createElementNS(svgNS, name);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  parent.append(node);
  return node;
}

function drawChart(chart, label, unit, color, valueAt) {
  const x = time => 44 + time / RUN_SECONDS * 548;
  const samples = Array.from({ length: 141 }, (_, i) => timelineSample(i / 10));
  const values = samples.map(valueAt);
  const min = 0, max = Math.ceil(Math.max(...values) * 1.06);
  const y = value => 75 - (value - min) / (max - min) * 59;
  svg(chart, 'title', {}, `${label} (${unit})`);
  for (const value of [min, max]) {
    svg(chart, 'line', { x1: 44, x2: 592, y1: y(value), y2: y(value), class: 'timeline-grid' });
    svg(chart, 'text', { x: 35, y: y(value) + 4, 'text-anchor': 'end' }, value);
  }
  for (const time of [0, 4, 8, 12, 14]) {
    svg(chart, 'line', { x1: x(time), x2: x(time), y1: 16, y2: 75, class: 'timeline-grid' });
    svg(chart, 'text', { x: x(time), y: 93, 'text-anchor': 'middle' }, `${time}초`);
  }
  if (label === '점 흐림 반지름') {
    svg(chart, 'line', { x1: 44, x2: 592, y1: y(FOCUS_RADIUS_MM), y2: y(FOCUS_RADIUS_MM), class: 'timeline-threshold' });
  }
  svg(chart, 'polyline', { points: samples.map((sample, i) => `${x(sample.time)},${y(values[i])}`).join(' '),
    class: `timeline-series ${color}` });
  const cursor = svg(chart, 'line', { y1: 10, y2: 77, class: 'timeline-cursor' });
  const dot = svg(chart, 'circle', { r: 4, class: `timeline-dot ${color}` });
  return sample => {
    cursor.setAttribute('x1', x(sample.time));
    cursor.setAttribute('x2', x(sample.time));
    dot.setAttribute('cx', x(sample.time));
    dot.setAttribute('cy', y(valueAt(sample)));
  };
}

export function mountTimeline(panel, { onSample, onLeave }) {
  const play = panel.querySelector('#timeline-play');
  const slider = panel.querySelector('#timeline-scrub');
  const rate = panel.querySelector('#timeline-rate');
  const clock = panel.querySelector('#timeline-clock');
  const phase = panel.querySelector('#timeline-phase');
  const leave = panel.querySelector('#timeline-leave');
  const hud = document.querySelector('#timeline-hud');
  const events = panel.querySelector('#timeline-events');
  const plots = panel.querySelector('#timeline-plots');
  const markers = [];
  const initial = timelineSample(0);
  let time = 0, playing = false, active = false, frame, startedAt, startTime;

  for (const [label, unit, color, valueAt] of readouts) {
    const figure = document.createElement('figure');
    const caption = document.createElement('figcaption');
    const title = document.createElement('b');
    const reading = document.createElement('span');
    title.textContent = label;
    caption.append(title, reading);
    figure.append(caption);
    const plot = svg(figure, 'svg', { viewBox: '0 0 612 100', role: 'img' });
    const update = drawChart(plot, label, unit, color, valueAt);
    markers.push(sample => {
      const value = valueAt(sample), delta = value - valueAt(initial);
      reading.dataset.value = String(value);
      reading.textContent = `${format(value)} ${unit} · Δ ${delta >= 0 ? '+' : '−'}${format(Math.abs(delta))}`;
      update(sample);
    });
    plots.append(figure);
  }

  function render(sample) {
    slider.value = sample.time;
    slider.setAttribute('aria-valuetext', `${format(sample.time)}초`);
    clock.textContent = `${format(sample.time)} / ${RUN_SECONDS}초`;
    const focused = sample.solution.screen.blurRadiusMm <= FOCUS_RADIUS_MM + 1e-12 ? ' · 초점 허용 범위' : '';
    phase.textContent = active ? `${sample.phase} · ${names[sample.solution.image.kind]}${focused}` : '시간 실험 대기';
    hud.hidden = !active;
    hud.textContent = `${format(sample.time)}초 · ${names[sample.solution.image.kind]}`;
    plotState.dataset.time = String(sample.time);
    for (const mark of markers) mark(sample);
  }

  function show(seconds) {
    const sample = timelineSample(seconds);
    if (!onSample(sample)) return false;
    time = sample.time;
    active = true;
    leave.disabled = false;
    render(sample);
    return true;
  }

  function pause() {
    playing = false;
    cancelAnimationFrame(frame);
    play.textContent = '재생';
  }

  function tick(now) {
    const target = Math.min(RUN_SECONDS, Math.floor((startTime + (now - startedAt) / 1000 * Number(rate.value)) * 12) / 12);
    if (target > time && !show(target)) return pause();
    if (target >= RUN_SECONDS) return pause();
    frame = requestAnimationFrame(tick);
  }

  const plotState = panel.querySelector('#timeline-state');
  play.addEventListener('click', () => {
    if (playing) return pause();
    if (!show(time === RUN_SECONDS ? 0 : time)) return;
    startTime = time;
    startedAt = performance.now();
    playing = true;
    play.textContent = '일시정지';
    frame = requestAnimationFrame(tick);
  });
  rate.addEventListener('change', () => {
    startTime = time;
    startedAt = performance.now();
  });
  slider.addEventListener('input', () => { pause(); show(Number(slider.value)); });
  slider.addEventListener('keydown', event => {
    const step = { ArrowLeft: -.1, ArrowDown: -.1, ArrowRight: .1, ArrowUp: .1, PageUp: 1, PageDown: -1 }[event.key];
    if (step === undefined && !['Home', 'End'].includes(event.key)) return;
    event.preventDefault();
    pause();
    show(event.key === 'Home' ? 0 : event.key === 'End' ? RUN_SECONDS : Math.round((time + step) * 100) / 100);
  });
  panel.querySelector('#timeline-reset').addEventListener('click', () => { pause(); show(0); });
  leave.addEventListener('click', onLeave);
  panel.addEventListener('toggle', () => { if (!panel.open) pause(); });
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
  for (const { time, label } of timelineEvents) {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = `${format(time)}초 · ${label}`;
    button.addEventListener('click', () => { pause(); show(time); });
    events.append(button);
  }

  function deactivate() {
    pause();
    active = false;
    time = 0;
    leave.disabled = true;
    render(initial);
  }

  render(initial);
  return { deactivate, pause, getState: () => ({ time, playing, active }) };
}
