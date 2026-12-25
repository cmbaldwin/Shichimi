import { Controller } from "@hotwired/stimulus"

// Holds a clip still at one point of its loop (0 to 1), for the key frame strip.
export default class extends Controller {
  static values = { at: Number }

  connect() {
    const seek = () => { this.element.currentTime = this.element.duration * this.atValue }
    if (this.element.readyState >= 1) seek()
    else this.element.addEventListener("loadedmetadata", seek, { once: true })
  }
}
