import type { InteractiveChoice } from '../types/interactive'

/** The next unresolved choice whose time window contains the frame. */
export function nextChoice(choices: InteractiveChoice[], resolved: Set<string>, frame: number, windowFrames: number) {
  return choices.find(choice => !resolved.has(choice.id) && frame >= choice.at_frame && frame < choice.at_frame + windowFrames)
}

/** Rewinding before a choice makes it playable again. */
export function choicesToReset(choices: InteractiveChoice[], frame: number) {
  return choices.filter(choice => choice.at_frame > frame).map(choice => choice.id)
}
