#!/usr/bin/env node
// Read a local Guitar Pro score in written order. No playback or repeat expansion.
'use strict';

const fs = require('node:fs');
const { createRequire } = require('node:module');
const path = require('node:path');
const usage = 'Usage: node gp.cjs input.gp [--export new.gp] > events.json';

function readBar(bar) {
  const full = bar.calculateDuration(false);
  const duration = bar.calculateDuration();
  const number = bar.index + 1;
  if (!(full > 0 && duration > 0)) throw Error(`Invalid meter or duration in bar ${number}`);
  return {
    bar: number, label: bar.barNumberText, tick: bar.start, duration,
    meter: [bar.timeSignatureNumerator, bar.timeSignatureDenominator],
    pickup: bar.isAnacrusis, marker: bar.section?.marker, section: bar.section?.text,
    // GP tempo positions are fractions of the full meter, even for pickups.
    tempos: bar.tempoAutomations.map(a => ({
      tick: bar.start + Math.round(a.ratioPosition * full), bpm: a.value, linear: a.isLinear
    }))
  };
}

function readTrack(track, barCount) {
  const notes = [], lyrics = [], chords = [], ties = new Map();
  let tied = 0;
  const staves = track.staves.map(staff => {
    if (staff.bars.length !== barCount) throw Error(`Bar count mismatch on track ${track.index + 1}`);
    for (const bar of staff.bars) {
      for (const voice of bar.voices) {
        for (const beat of voice.beats) {
          const at = {
            bar: bar.index + 1, staff: staff.index + 1, voice: voice.index + 1,
            tick: beat.absolutePlaybackStart, offset: beat.playbackStart
          };
          const where = `track ${track.index + 1}, bar ${at.bar}, tick ${at.offset}`;
          beat.lyrics?.forEach((text, i) => {
            if (text) lyrics.push({ ...at, verse: i + 1, text });
          });
          if (beat.hasChord) chords.push({ ...at, name: beat.chord.name });
          for (const n of beat.notes) {
            // alphaTab resolves transposition, capo and percussion output in realValue.
            const midi = n.realValue, duration = beat.playbackDuration;
            if (!Number.isInteger(midi) || midi < 0 || midi > 127 || !(duration > 0)) {
              throw Error(`Invalid note at ${where}`);
            }
            let event;
            if (n.isTieDestination) {
              // Link by note identity so simultaneous unisons stay independent.
              event = ties.get(n.tieOrigin);
              if (!event || event.midi !== midi || Math.abs(event.tick + event.duration - at.tick) > 1) {
                throw Error(`Broken or non-contiguous tie at ${where}`);
              }
              ties.delete(n.tieOrigin);
              event.duration = at.tick + duration - event.tick;
              tied++;
            } else {
              event = { ...at, midi, duration };
              if (n.isPercussion) event.articulation = n.percussionArticulation;
              if (staff.showTablature && n.isStringed && !n.isPercussion) {
                event.string = staff.tuning.length + 1 - n.string;
                event.fret = n.fret;
              }
              if (n.isDead) event.dead = true;
              notes.push(event);
            }
            if (n.isTieOrigin) ties.set(n, event);
          }
        }
      }
    }
    return {
      percussion: staff.isPercussion, tab: staff.showTablature,
      tuning: staff.isPercussion ? [] : staff.tuning, capo: staff.capo
    };
  });
  if (ties.size) throw Error(`Unresolved ties on track ${track.index + 1}`);
  for (const items of [notes, lyrics, chords]) items.sort((a, b) => a.tick - b.tick);
  return {
    track: track.index + 1, name: track.name, shortName: track.shortName,
    muted: track.playbackInfo.isMute, staves,
    counts: { attacks: notes.length, tied, lyrics: lyrics.length, chords: chords.length },
    notes, lyrics, chords
  };
}

function inspect(file, output) {
  const load = createRequire(path.resolve('package.json'));
  let at;
  try {
    at = load('@coderline/alphatab');
  } catch (error) {
    if (error.code !== 'MODULE_NOT_FOUND') throw error;
    throw Error('Install @coderline/alphatab@1.9 in the working directory or set NODE_PATH.');
  }
  const loadScore = bytes => at.importer.ScoreLoader.loadScoreFromBytes(bytes);
  let score = loadScore(fs.readFileSync(file));
  let data;
  if (output) {
    if (path.extname(output).toLowerCase() !== '.gp') throw Error('Expected a new .gp path');
    data = new at.exporter.Gp7Exporter().export(score, new at.Settings());
    score = loadScore(data);
  }
  if (!score.masterBars.length || !score.tracks.length) throw Error('Missing bars or tracks');
  const result = {
    ticksPerQuarter: 960, initialBpm: score.tempo,
    bars: score.masterBars.map(readBar),
    tracks: score.tracks.map(t => readTrack(t, score.masterBars.length))
  };
  if (output) fs.writeFileSync(output, data, { flag: 'wx' });
  return result;
}

try {
  const [file, ...extra] = process.argv.slice(2);
  if (!file || (extra.length && (extra.length !== 2 || extra[0] !== '--export'))) throw Error(usage);
  if (file === '--help') console.log(usage);
  else console.log(JSON.stringify(inspect(file, extra[1])));
} catch (error) {
  console.error('read_gp:', error.message || String(error));
  process.exitCode = 1;
}
