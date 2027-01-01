import * as THREE from "three";

import { INSIDE_LABELS, LABELLED_PARTS, PART_LABELS } from "./catalogue.js";
import { MAGAZINE_CAPACITY, SELECTOR_ORDER } from "./simulation.js";

const MM = 0.001;
const CLICK_PIXELS = 5;
const DRAG_AXES = {
  charging_handle: [-1, 0, 0], charging_bar: [-1, 0, 0],
  stock_body: [1, 0, 0], buttpad: [1, 0, 0], stock_latch: [1, 0, 0],
};
const MAGAZINE_PARTS = new Set(["magazine", "magazine_floorplate", "feed_lips"]);
const HINTS = {
  charging_handle: "Drag back to rack", trigger: "Press and hold to fire", selector_left: "Click for next mode", selector_right: "Click for next mode",
  magazine: "Drag down to remove", magazine_floorplate: "Drag down to remove", bolt_catch: "Click to release the bolt", bolt_release_right: "Click to release the bolt",
  magazine_release_button: "Click to drop the magazine", magazine_release_lever: "Click to drop the magazine", dust_cover: "Click to open or close",
  stock_body: "Drag to telescope", buttpad: "Drag to telescope", stock_latch: "Drag to telescope", stock_strut: "Click to fold", stock_hinge: "Click to fold",
};

const LABEL_OFFSETS = [0, -1, 1, -2, 2, -3, 3, -4, 4].flatMap((row) => [0, -1, 1].map((column) => ({ x: column * 96, y: row * 21 - 22 }))).sort((a, b) => Math.hypot(a.x, (a.y + 22) * 1.6) - Math.hypot(b.x, (b.y + 22) * 1.6));
const LABEL_HEIGHT = 20;
const find = (selector) => document.querySelector(selector);

export class Interface {
  constructor({ stage, weapon, sim, actions }) {
    Object.assign(this, { stage, weapon, sim, actions });
    this.pointer = new THREE.Vector2(9, 9);
    this.raycaster = new THREE.Raycaster();
    this.grab = null;
    this.hovered = null;
    this.labels = this.buildLabels();
    this.bindPointer();
    this.bindButtons();
    this.bindKeys();
    this.bindSliders();
    find("#capacity").textContent = `/ ${MAGAZINE_CAPACITY}`;
  }

  get canOperate() {
    return this.weapon.exploded < 0.02;
  }

  buildLabels() {
    const layer = find("#labels");
    return LABELLED_PARTS.map((name) => {
      const element = document.createElement("div");
      element.className = "label";
      element.textContent = PART_LABELS[name];
      const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
      find("#leaders").append(line);
      layer.append(element);
      return { name, element, line, width: 0, isInside: INSIDE_LABELS.includes(name), point: new THREE.Vector3() };
    });
  }

  partUnderPointer() {
    this.raycaster.setFromCamera(this.pointer, this.stage.camera);
    const meshes = [...this.weapon.parts.values()].filter(({ mesh }) => mesh.visible).map(({ mesh }) => mesh);
    const hits = this.raycaster.intersectObjects(meshes, false);
    const { mode, cutPlane } = this.weapon;
    const isShown = ({ object, point }) => (mode === "xray" ? object.material !== object.userData.ghost || HINTS[object.name] : mode !== "cutaway" || object.material !== object.userData.sliced || cutPlane.distanceToPoint(point) >= -1e-5);
    return hits.find(isShown)?.object.name ?? null;
  }

  placePointer(event) {
    this.pointer.set((event.clientX / innerWidth) * 2 - 1, 1 - (event.clientY / innerHeight) * 2);
  }

  millimetresAlong(axis, origin, from, to) {
    const { camera } = this.stage;
    const start = origin.clone().project(camera);
    const direction = new THREE.Vector3(axis[0], axis[2], -axis[1]).transformDirection(this.weapon.root.matrixWorld);
    const end = origin.clone().addScaledVector(direction, 0.05).project(camera);
    const screen = new THREE.Vector2((end.x - start.x) * innerWidth, (start.y - end.y) * innerHeight).multiplyScalar(0.5);
    const perMillimetre = screen.length() / 50;
    if (perMillimetre < 0.15) return 0;
    return new THREE.Vector2(to.x - from.x, to.y - from.y).dot(screen.normalize()) / perMillimetre;
  }

  bindPointer() {
    const canvas = this.stage.renderer.domElement;
    canvas.addEventListener("pointerdown", (event) => {
      if (event.button !== 0) return;
      this.actions.wake();
      this.placePointer(event);
      const part = this.partUnderPointer();
      if (!part || !HINTS[part] || !this.canOperate) return;
      event.stopImmediatePropagation();
      canvas.setPointerCapture(event.pointerId);
      this.beginGrab(part, event);
    }, { capture: true });
    canvas.addEventListener("pointermove", (event) => {
      this.placePointer(event);
      if (this.grab) this.moveGrab(event);
    });
    for (const type of ["pointerup", "pointercancel"]) canvas.addEventListener(type, () => this.endGrab());
    canvas.addEventListener("pointerleave", () => !this.grab && this.pointer.set(9, 9));
  }

  beginGrab(part, event) {
    const { sim, weapon } = this;
    const origin = weapon.screenAnchor(part, new THREE.Vector3());
    this.grab = { part, origin, from: { x: event.clientX, y: event.clientY }, moved: 0, handle: sim.handle.travel, slide: sim.stock.slide, magazine: sim.magazine?.slide ?? 0 };
    if (part === "trigger") sim.pullTrigger();
    if (part.startsWith("charging")) sim.holdHandle(sim.handle.travel);
  }

  moveGrab(event) {
    const { grab, sim, weapon } = this;
    const to = { x: event.clientX, y: event.clientY };
    grab.moved = Math.max(grab.moved, Math.hypot(to.x - grab.from.x, to.y - grab.from.y));
    if (grab.moved < CLICK_PIXELS) return;
    if (MAGAZINE_PARTS.has(grab.part)) sim.holdMagazine(grab.magazine + this.millimetresAlong(weapon.joints.magazine.axis, grab.origin, grab.from, to));
    const axis = DRAG_AXES[grab.part];
    if (!axis) return;
    const distance = this.millimetresAlong(axis, grab.origin, grab.from, to);
    if (grab.part.startsWith("charging")) sim.holdHandle(grab.handle + distance);
    else sim.setStockSlide(grab.slide + (sim.stock.fold > 0.5 ? -distance : distance));
  }

  endGrab() {
    const { grab, sim } = this;
    if (!grab) return;
    this.grab = null;
    if (grab.part === "trigger") sim.releaseTrigger();
    if (grab.part.startsWith("charging")) sim.releaseHandle();
    if (MAGAZINE_PARTS.has(grab.part)) sim.releaseMagazine();
    if (grab.moved < CLICK_PIXELS) this.click(grab.part);
  }

  click(part) {
    const { sim, actions } = this;
    if (part.startsWith("selector")) sim.cycleSelector();
    if (part === "bolt_catch" || part === "bolt_release_right") sim.pressBoltRelease();
    if (part.startsWith("magazine_release")) actions.run("dropMagazine");
    if (part === "dust_cover") sim.toggleCover();
    if (part === "stock_strut" || part === "stock_hinge") sim.toggleStockFold();
  }

  bindButtons() {
    for (const button of document.querySelectorAll("[data-action]")) {
      if (button.dataset.action === "fire") continue;
      button.addEventListener("click", () => {
        this.actions.wake();
        this.actions.run(button.dataset.action, button.dataset.value);
        button.blur();
      });
    }
    const fire = find('[data-action="fire"]');
    fire.addEventListener("pointerdown", (event) => {
      fire.setPointerCapture(event.pointerId);
      this.actions.wake();
      if (this.canOperate) this.sim.pullTrigger();
    });
    for (const type of ["pointerup", "pointercancel"]) fire.addEventListener(type, () => this.sim.releaseTrigger());
    fire.addEventListener("contextmenu", (event) => event.preventDefault());
    document.body.classList.toggle("panel-closed", matchMedia("(max-width: 820px)").matches);
    find("#fold-panel").addEventListener("click", () => document.body.classList.toggle("panel-closed"));
  }

  bindKeys() {
    const keys = {
      KeyR: ["reload"], KeyV: ["cycleSelector"], KeyC: ["charge"], KeyB: ["boltRelease"], KeyL: ["lockOpen"], KeyM: ["toggleMagazine"], KeyU: ["unload"],
      KeyO: ["cover"], KeyF: ["fold"], KeyT: ["telescope"], KeyX: ["mode", "xray"], KeyZ: ["mode", "cutaway"], KeyE: ["explode"], KeyN: ["labels"],
      KeyP: ["pause"], Period: ["step"], KeyJ: ["clearFault"], Digit1: ["view", "right"], Digit2: ["view", "left"], Digit3: ["view", "port"], Digit4: ["view", "controls"], Digit5: ["view", "muzzle"], Digit6: ["view", "top"],
    };
    addEventListener("keydown", (event) => {
      if (event.metaKey || event.ctrlKey || event.altKey || find("#prompts").open) return;
      this.actions.wake();
      if (event.code === "Space") {
        event.preventDefault();
        if (!event.repeat && this.canOperate) this.sim.pullTrigger();
        return;
      }
      const action = keys[event.code];
      if (action && (!event.repeat || event.code === "Period")) this.actions.run(...action);
    });
    addEventListener("keyup", (event) => event.code === "Space" && this.sim.releaseTrigger());
    addEventListener("blur", () => {
      this.sim.releaseTrigger();
      this.endGrab();
    });
  }

  bindSliders() {
    find("#explode").addEventListener("input", (event) => this.actions.run("explode", Number(event.target.value)));
    find("#speed").addEventListener("input", (event) => this.actions.run("speed", 10 ** Number(event.target.value)));
  }

  update({ mode, showLabels, speed, isPaused, isMuted, frameMs }) {
    const { sim } = this;
    this.updateHover();
    this.updateLabels(showLabels);
    const loaded = sim.magazine?.rounds ?? 0;
    find("#rounds").textContent = sim.magazine ? String(loaded).padStart(2, "0") : "--";
    find("#chamber").dataset.state = sim.round ? sim.round.kind : "empty";
    find("#chamber-text").textContent = this.chamberText();
    find("#status").textContent = this.statusText();
    find("#status").classList.toggle("alert", Boolean(sim.faultLabel));
    for (const element of document.querySelectorAll("[data-mode-light]")) element.classList.toggle("on", element.dataset.modeLight === sim.selector.mode);
    for (const element of document.querySelectorAll('[data-action="mode"]')) element.setAttribute("aria-pressed", element.dataset.value === mode);
    for (const [selector, isOn] of [["labels", showLabels], ["pause", isPaused], ["mute", isMuted]]) find(`[data-action="${selector}"]`).setAttribute("aria-pressed", isOn);
    find('[data-action="toggleMagazine"] span').textContent = sim.magazine ? "Drop magazine" : "Insert magazine";
    find("#speed-text").textContent = speed >= 0.995 ? "1×" : `${speed.toFixed(speed < 0.1 ? 3 : 2)}×`;
    find("#explode").value = this.actions.explodeTarget();
    find("#performance").textContent = `${Math.round(1000 / frameMs)} fps`;
    document.body.classList.toggle("exploded", !this.canOperate);
  }

  chamberText() {
    const { round } = this.sim;
    if (!round) return "Chamber empty";
    if (round.lift < 1) return "Feeding";
    return { live: "Round chambered", spent: "Spent case", dud: "Dud in chamber" }[round.kind];
  }

  statusText() {
    const { sim } = this;
    if (!this.canOperate) return "Taken apart. Close the exploded view to operate.";
    if (sim.faultLabel) return `${sim.faultLabel}. Press J to clear.`;
    if (sim.isHeldOpen) return sim.magazine?.rounds === 0 ? "Empty, bolt held open. Press R to reload." : "Bolt locked open. Press B to release.";
    if (sim.pendingFault) return "Fault armed for the next shot";
    if (sim.selector.mode === "safe") return "Safe";
    return "";
  }

  updateHover() {
    const part = this.grab?.part ?? this.partUnderPointer();
    const tip = find("#tip");
    if (part !== this.hovered) {
      this.hovered = part;
      this.weapon.highlight(this.canOperate && HINTS[part] ? part : null);
      this.stage.renderer.domElement.style.cursor = this.canOperate && HINTS[part] ? "pointer" : "grab";
      tip.hidden = !part;
      tip.innerHTML = "";
      if (part) {
        const name = document.createElement("b");
        name.textContent = PART_LABELS[part];
        tip.append(name, this.canOperate ? HINTS[part] ?? "" : "");
      }
    }
    if (part) tip.style.transform = `translate(${((this.pointer.x + 1) / 2) * innerWidth + 16}px, ${((1 - this.pointer.y) / 2) * innerHeight + 16}px)`;
  }

  updateLabels(isShown) {
    find("#labels").hidden = !isShown;
    if (!isShown) return;
    const taken = [];
    const showInside = this.weapon.mode !== "solid" || !this.canOperate;
    for (const label of this.labels) {
      const { name, element, line, point } = label;
      this.weapon.screenAnchor(name, point).project(this.stage.camera);
      const isHidden = point.z > 1 || !this.weapon.parts.get(name).mesh.visible || (label.isInside && !showInside);
      element.hidden = isHidden;
      line.style.display = isHidden ? "none" : "";
      if (isHidden) continue;
      label.width ||= element.offsetWidth;
      const x = ((point.x + 1) / 2) * innerWidth;
      const y = ((1 - point.y) / 2) * innerHeight;
      const isFree = (offset) => taken.every((other) => Math.abs(other.x - x - offset.x) > (other.width + label.width) / 2 + 4 || Math.abs(other.y - y - offset.y) > LABEL_HEIGHT);
      const offset = LABEL_OFFSETS.find(isFree) ?? LABEL_OFFSETS[0];
      taken.push({ x: x + offset.x, y: y + offset.y, width: label.width });
      element.style.transform = `translate(${x + offset.x}px, ${y + offset.y}px) translate(-50%, -50%)`;
      for (const [key, value] of Object.entries({ x1: x, y1: y, x2: x + offset.x, y2: y + offset.y })) line.setAttribute(key, value);
    }
  }
}
