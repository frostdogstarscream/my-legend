export interface InteractiveOption {
  id: string
  label: string
  target_flow_id: string | null
  target_frame: number | null
  ending: boolean
}
export interface InteractiveChoice {
  id: string
  at_frame: number
  prompt: string
  options: InteractiveOption[]
}
export interface InteractiveEpisode {
  episode: { id: string; flow_id: string; episode_no: number; title: string; series_title: string }
  choices: InteractiveChoice[]
  traits: { character_id: string; name: string; power: number; tags: string[] }[]
}
