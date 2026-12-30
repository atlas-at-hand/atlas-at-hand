// The clock of a happening over the map: play and pause, the time, a slider with its moments, and the speed.

import { type CSSProperties, useSyncExternalStore } from 'react';
import { guesses } from '../happenings/happenings';
import { type Player, secondAt, SPEEDS } from '../happenings/player';
import { formatTime } from '../happenings/time';
import { t } from '../i18n';

export function PlayerBar({ player, onMoment }: { player: Player; onMoment: (moment: number) => void }) {
  const playing = useSyncExternalStore(player.subscribe, () => player.playing);
  const speed = useSyncExternalStore(player.subscribe, () => player.speed);
  const position = useSyncExternalStore(player.subscribe, () => Math.round(player.position * 10) / 10);
  const { happening, course, length } = player;
  const time = formatTime(happening, player.minute);
  const next = SPEEDS[(SPEEDS.indexOf(speed as (typeof SPEEDS)[number]) + 1) % SPEEDS.length]!;
  return (
    <div className="player" role="group" aria-label={t('player')} data-testid="player">
      <button type="button" className="play" aria-label={t(playing ? 'playerPause' : 'playerPlay')} onClick={() => (playing ? player.pause() : player.play())}>
        <svg viewBox="-12 -12 24 24" width="24" height="24" aria-hidden="true"><path d={playing ? 'M-6,-7H-2V7H-6ZM2,-7H6V7H2Z' : 'M-5,-8L8,0L-5,8Z'} /></svg>
      </button>
      <div className="course">
        <span className="time">{time}</span>
        <div className="track">
          <input
            type="range" min={0} max={length} step={0.1} value={position} aria-label={t('playerTime')} aria-valuetext={time}
            onChange={(event) => player.seek(Number(event.target.value))}
          />
          {happening.moments.map(({ m, title }, i) => (
            <button key={i} type="button" tabIndex={-1} aria-hidden="true" title={title} style={{ '--at': secondAt(course, m) / length } as CSSProperties} onClick={() => onMoment(i)} />
          ))}
        </div>
      </div>
      {guesses(happening) && <p className="legend">{t(happening.streets ? 'routesDashed' : 'waysDashed')}</p>}
      <button type="button" className="speed" aria-label={t('playerSpeed', { speed })} onClick={() => player.setSpeed(next)}>{speed}×</button>
    </div>
  );
}
