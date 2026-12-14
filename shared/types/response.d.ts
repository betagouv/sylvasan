import type {
  Placette,
  Survey,
  SurveyDisplay,
  SurveyFollowUp,
  SurveySchema,
} from "./survey"
import type { UserDisplay } from "./api"

export type LocalResponseStatus = "draft" | "pending" | "synced"
export type BackendResponseStatus = "draft" | "submitted" | "exported"

export interface LocalResponse {
  localId: string
  surveyId: number
  surveyTitle: string
  backendId?: number // mis une fois que le backend confirme la sauvegarde
  status: LocalResponseStatus
  data: Record<string, unknown>
  context: Record<string, unknown>
  creationDate: string
  modificationDate: string
  surveyFollowUp: SurveyFollowUp | null
  parentResponse: number | null
  // Champs spécifiques aux observations sur placette (placettes existantes uniquement pour l'instant)
  placetteSurveyId?: number
  placetteId?: number
}

// Correspond à ResponseSerializer
export interface ResponseWrite {
  clientId?: string
  survey: number
  respondant: number | null
  data: Record<string, unknown>
  context?: Record<string, unknown>
}

// Correspond à FollowUpResponseSerializer
export interface FollowUpResponseWrite {
  clientId?: string
  surveyFollowUp: number
  parentResponse: number
  data: Record<string, unknown>
  context?: Record<string, unknown>
}

// Correspond à GeoFollowUpSerializer
export interface GeoFollowUp {
  id: number
  creationDate: string
  survey: {
    title: string
    actionColor: string
    actionIcon: string
  } | null
  respondant: UserDisplay | null
}

// Correspond à GeoResponseSerializer.get_display_fields
export interface DisplayField {
  label: string
  value: string
  vocabulary?: string
}

// Correspond à GeoResponseSerializer
export interface ResponseGeo {
  id: number
  surveyId: number | null
  surveyTitle: string | null
  status: BackendResponseStatus
  creationDate: string
  lat: number
  lon: number
  respondant: UserDisplay | null
  followUps: GeoFollowUp[]
  displayFields: DisplayField[]
}

// Correspond à ResponseDisplaySerializer
export interface ResponseDisplay {
  id: number
  survey: SurveyDisplay | null
  placetteSurvey?: { id: number; title: string } | null
  placetteLabel?: String | null
  respondant: UserDisplay | null
  status: BackendResponseStatus
  creationDate: string
}

// Correspond à FullResponseSerializer
export interface ResponseFull {
  id: number
  survey: Survey | null
  surveyFollowUp: SurveyFollowUp | null
  parentResponse: number | null
  respondant: UserDisplay | null
  data: Record<string, unknown>
  context: Record<string, unknown> | null
  status: BackendResponseStatus
  creationDate: string
  followUpResponses?: ResponseFull[]
  // Champs spécifiques aux observations sur placette (placettes existantes uniquement pour l'instant)
  placette?: Placette | null
  placetteSurvey?: {
    id: number
    title: string
    jsonSchema?: SurveySchema
    placetteSchema?: SurveySchema
  } | null
  placetteSurveyId?: number
  placetteId?: number
}
