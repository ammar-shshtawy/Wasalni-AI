import { api } from './api'

// Uses the existing FastAPI transport/error handling without adding routing logic to Vue.
export function visualizeSearch(request) {
  return api('/api/routes/visualize', request)
}
