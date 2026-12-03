import { DEFAULT_CONFIG, solveOptics } from './physics.js';

export const RUN_SECONDS = 14;
export const FOCUS_RADIUS_MM = .10;
const ramp = (t, start, end) => Math.min(1, Math.max(0, (t - start) / (end - start)));
const parallelTime = 8 + (300 - 150) / 45;
const enterTolerance = 4 - FOCUS_RADIUS_MM / .9;
const exitTolerance = 8 + (300 - 300 / (1 + FOCUS_RADIUS_MM / 3)) / 45;

export const timelineEvents = Object.freeze([
  { time: 0, label: '초기 상대 포집 광량 최대' },
  { time: enterTolerance, label: '초점 허용 구간 진입' },
  { time: 4, label: '최소 흐림 · 스크린 초점' },
  { time: 8, label: '조리개 6 mm · 포집량 최저' },
  { time: exitTolerance, label: '초점 허용 구간 이탈' },
  { time: parallelTime, label: '실상·허상 경계 · 평행광' },
  { time: 12, label: '이동 종료 · 상태 유지' },
]);

export function timelineSample(seconds) {
  if (!Number.isFinite(seconds)) throw new TypeError('Timeline time must be finite');
  const time = Math.min(RUN_SECONDS, Math.max(0, seconds));
  const config = {
    ...DEFAULT_CONFIG,
    objectDistanceMm: time === parallelTime ? 150 : 300 - 180 * ramp(time, 8, 12),
    screenDistanceMm: 420 - 120 * ramp(time, 0, 4),
    apertureDiameterMm: 18 - 12 * ramp(time, 4, 8),
  };
  const solution = solveOptics(config);
  const phase = time < 4 ? '스크린 초점 탐색'
    : time < 8 ? '조리개 축소'
      : time < 12 ? '물체가 초점을 통과' : '장치 정지 · 상태 유지';
  return { time, config, solution, phase };
}
