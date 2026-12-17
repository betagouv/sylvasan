import type { Organisation, Pole, UserDisplay } from "./api"

export type FieldType = "string" | "number" | "boolean" | "array" | "object"

export type ConditionOperator =
  | "eq" // field === value
  | "neq" // field !== value
  | "in" // value.includes(field)  — field is one of a list
  | "not_in" // !value.includes(field)
  | "contains" // field.includes(value)  — field array contains an item
  | "not_contains" // !field.includes(value)

export type LogicalOperator = "and" | "or"

export type LocalImageItem = { file: string }
export type FilesystemImageItem = { type: "local"; path: string }
export type RemoteImageItem = {
  id: number
  thumbnail: string | null
  fileUrl?: string
}
export type ImageItem = LocalImageItem | FilesystemImageItem | RemoteImageItem

export interface SimpleCondition {
  field: string
  operator: ConditionOperator
  value: unknown
}

export interface CompoundCondition {
  operator: LogicalOperator
  conditions: Condition[]
}

export type Condition = SimpleCondition | CompoundCondition

export interface FieldValidation {
  maxLength?: number
  minLength?: number
  pattern?: string
  min?: number | string
  max?: number | string
  required_if?: Condition
  numberType?: "integer" | "float"
  // Pour le type array
  minItems?: number
  maxItems?: number
}

export interface FieldUI {
  widget?: FieldWidget
  choices?: DsfrSelectOption[] | DsfrCheckboxProps[]
  hint?: string
  placeholder?: string
  textarea?: boolean
  activeText?: string
  inactiveText?: string
  // Pour le type array
  addLabel?: string
  // Pour le type select
  unselectedText?: string
}

export type FieldDefault = "today" | (string & {})

export interface SurveyField {
  id: string
  type: FieldType
  label: string
  required?: boolean
  default?: FieldDefault
  vocabulary?: string
  condition?: Condition
  validation?: FieldValidation
  ui?: FieldUI
  fields?: SurveyField[] // Pour les types array et object
}

export type FieldWidget =
  | "input"
  | "number"
  | "select"
  | "radio"
  | "checkboxes"
  | "switch"
  | "date"
  | "array"
  | "autocomplete"
  | "map"
  | "image"
  | "object"

export interface SurveyPage {
  id: string
  title?: string
  fields: string[]
}

export interface SurveySchema {
  version: string
  fields: SurveyField[]
  pages?: SurveyPage[]
}

export interface SurveyFollowUp {
  id: number
  organisation: Organisation | null
  pole: Pole | null
  title: string
  jsonSchema: SurveySchema | null
  actionLabel: string
  actionIcon: string
  actionColor: string
  createdBy: number | null
}

export interface Survey {
  kind?: string
  id: number
  title: string
  jsonSchema: SurveySchema
  surveyType: string
  followUps: SurveyFollowUp[]
  isPublished?: boolean
  creationDate?: string
}

export interface VocabularyEntry {
  id?: number
  code: string
  label: string
  position: number | null
}

export interface VocabularySet {
  id: number
  code: string
  name: string
  entries?: VocabularyEntry[]
  organisationName?: string | null
}

export interface PlacetteSurvey {
  kind?: string
  id: number
  title: string
  organisation: Organisation | null
  pole: Pole | null
  isPublished?: boolean
  jsonSchema: SurveySchema
  placetteSchema: SurveySchema
  placettes?: Placette[]
  dsfDispositifId: number | null
  creationDate?: string
  modificationDate?: string
}

export interface Commune {
  codeInsee: string
  nom: string
  dep: string
}

export interface Placette {
  id: number
  label: string
  code: string
  lat: number
  lon: number
  createdBy?: UserDisplay | null
  accessors?: UserDisplay[]
  characteristics: object
  dsfCoCode: string | null
  commune: Commune | null
}

export interface MapValue {
  lat: number
  lon: number
  gpsAccuracy?: number
  userSelected?: boolean
}
