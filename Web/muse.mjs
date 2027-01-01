// The player supplies the parsed manifest and its absolute URL.
// Media frames start at zero; loop handoff frames use Blender's 1..192 numbering.
const periods = ['01_Dawn', '02_Sunrise', '03_Noon', '04_Sunset', '05_Night'];
export function museTimeline(spec, manifestURL) {
  if (spec.version !== 1 || spec.provider !== 'Muse' || spec.width !== 1920 ||
      spec.height !== 1080 || spec.fps !== 24 || spec.loopFrames !== 192 ||
      JSON.stringify(spec.periods) !== JSON.stringify(periods) ||
      spec.transitions.length !== 4) throw new Error('Unexpected Muse timeline');
  const clips = spec.transitions.map((clip, i) => {
    const {from, to, file, frames, exitLoopFrame, enterLoopFrame} = clip;
    if (from !== periods[i] || to !== periods[i+1] ||
        file !== from + '_to_' + to + '_1080p.mp4') throw new Error('Wrong transition order or name');
    if ([frames, exitLoopFrame, enterLoopFrame].every(v => v === null)) return null;
    if (!Number.isSafeInteger(frames) || frames < 2 ||
        ![exitLoopFrame, enterLoopFrame].every(n => Number.isInteger(n) && n >= 1 && n <= 192))
      throw new Error('Missing duration or handoff frame');
    return {from, to, src: new URL(file, manifestURL).href, frames,
            duration: frames/24, exitLoopFrame, enterLoopFrame};
  });
  // Absolute slider position 0..4. Null means keep the current picture, no media request.
  return function at(position) {
    if (!Number.isFinite(position)) throw new RangeError('Invalid slider position');
    const x = Math.max(0, Math.min(4, position));
    if (Number.isInteger(x)) return {kind:'loop', period:periods[x]};
    const i = Math.floor(x), clip = clips[i];
    if (!clip) return null;
    const frame = Math.round((x-i)*(clip.frames-1));
    return {...clip, kind:'transition', frame, time:frame/24};
  };
}
