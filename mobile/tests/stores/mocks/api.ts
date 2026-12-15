import { vi } from "vitest"
import { useApiFetch } from "../../../src/utils/data-fetching"

const mockUser = { id: 1, username: "jean", email: "jean@example.com" }

function makePostMock(ok: boolean, data: unknown, status = ok ? 200 : 401) {
  return {
    post: () => ({
      json: () =>
        Promise.resolve({
          response: { value: { ok, status } },
          data: { value: data },
        }),
    }),
  }
}

function makeGetMock(ok: boolean, data: unknown, status = ok ? 200 : 401) {
  return {
    get: () => ({
      json: () =>
        Promise.resolve({
          response: { value: { ok, status } },
          data: { value: data },
        }),
    }),
  }
}

export const setupApiMocks = ({
  tokenOk = true,
  tokenData = { access: "a1", refresh: "r1" },
  meOk = true,
  meData = mockUser,
  refreshOk = true,
  refreshData = { access: "newAccess" },
  surveyOk = true,
  surveysData = [],
  placetteSurveysOk = true,
  placetteSurveysData = [],
  responsesOk = true,
  responsesData = [],
  vocabulariesOk = true,
  vocabulariesData = [],
} = {}) => {
  ;(useApiFetch as ReturnType<typeof vi.fn>).mockImplementation(
    (url: string) => {
      if (url === "/mobile/token/") return makePostMock(tokenOk, tokenData)
      if (url === "/mobile/token/refresh/")
        return makePostMock(refreshOk, refreshData)
      if (url === "/auth/me/") return makeGetMock(meOk, meData)
      if (url === "/mobile/surveys/") return makeGetMock(surveyOk, surveysData)
      if (url === "/mobile/placette-surveys/")
        return makeGetMock(placetteSurveysOk, placetteSurveysData)
      if (url === "/mobile/responses/")
        return makeGetMock(responsesOk, responsesData)
      if (url === "/mobile/vocabularies/")
        return makeGetMock(vocabulariesOk, vocabulariesData)
      throw new Error(`Unexpected useApiFetch call with URL: ${url}`)
    }
  )
}
