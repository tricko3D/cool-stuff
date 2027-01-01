const STEP = 0.0001;
const GRAVITY = 9810;
const RETURN_ACCELERATION = 68000;
const RECOIL_SPEED = 3120;
const BUFFER_RESTITUTION = 0.05;
const GAS_DELAY = 0.0012;
const HAMMER_ACCELERATION = 4.8e6;
const TRIGGER_RATE = 1 / 0.028;
const TRIGGER_BREAK = 0.85;
const TRIGGER_RESET = 0.5;
const SAFE_TRIGGER_TRAVEL = 0.12;
const STRIP_BOLT_TRAVEL = 35.4;
const RETURN_TO_MAGAZINE_TRAVEL = 38;
const EJECT_SPENT_TRAVEL = 27;
const EJECT_LIVE_TRAVEL = 31;
const STOVEPIPE_CARRIER_STOP = 21;
const DOUBLE_FEED_CARRIER_STOP = 37;
const JAM_CLEAR_TRAVEL = 48;
const HANDLE_RETURN_SPEED = 900;
const HAND_SPEED = 620;
const INSERT_SPEED = 620;
const MAGAZINE_DETACH = 150;
const MAGAZINE_SEAT = 12;
const STACK_SETTLE_RATE = 1 / 0.016;
const MUZZLE_X = 413.6;
const BULLET_ACCELERATION = 3.2e8;
const BULLET_RANGE = 6000;

export const MAGAZINE_CAPACITY = 35;
export const SELECTOR_ORDER = ["safe", "semi", "auto"];
export const FAULTS = ["dud", "stovepipe", "doubleFeed"];

const approach = (value, target, amount) => (value < target ? Math.min(value + amount, target) : Math.max(value - amount, target));

export class Simulation {
  constructor(joints) {
    const { carrier, bolt, hammer, magazine, stock_slide: slide, stock_fold: fold, stock_lift: lift } = joints.joints;
    this.limits = {
      travel: carrier.limits_mm[1], heldOpen: carrier.held_open_mm, unlock: bolt.unlock_travel_mm, hammerCocked: hammer.limits_deg[1],
      magazine: magazine.limits_mm[1], stockSlides: slide.detents_mm, stockFold: fold.limits_deg[1], stockLift: lift.limits_mm[1],
    };
    this.hammerFollow = hammer.follow_deg_per_mm_step;
    this.chamberHead = joints.chamber_head_x_mm;
    this.accumulator = 0;
    this.time = 0;
    this.events = [];
    this.reset();
  }

  reset() {
    this.carrier = { travel: 0, speed: 0, gasIn: null };
    this.hammer = { angle: this.limits.hammerCocked, speed: 0, sear: "cocked" };
    this.trigger = { pull: 0, wanted: 0, isReleasing: false };
    this.selector = { mode: "semi", angle: 90 };
    this.handle = { travel: 0, wanted: null, speed: HAND_SPEED, isReleasing: false };
    this.stop = { raised: false, rise: 0, held: false, released: 0 };
    this.cover = { angle: 0, wanted: 0 };
    this.stock = { slide: 0, wantedSlide: 0, fold: 0, wantedFold: 0, lift: 0 };
    this.magazine = this.freshMagazine(MAGAZINE_CAPACITY, "seated");
    this.round = { kind: "live", lift: 1, serial: 0 };
    this.stuckCase = false;
    this.jam = null;
    this.pendingFault = null;
    this.bullets = [];
    this.queue = [];
    this.shots = 0;
    this.emit("reset");
  }

  freshMagazine(rounds, state) {
    return { rounds, state, slide: state === "seated" ? 0 : this.limits.magazine, speed: 0, wanted: null, isReleasing: false, settle: 0 };
  }

  emit(type, details = {}) {
    this.events.push({ type, time: this.time, ...details });
  }

  drainEvents() {
    return this.events.splice(0);
  }

  get boltTravel() {
    return Math.max(this.carrier.travel - this.limits.unlock, 0);
  }

  get isBusy() {
    return this.queue.length > 0;
  }

  get isHeldOpen() {
    return this.stop.raised && this.carrier.speed === 0 && this.carrier.travel >= this.limits.heldOpen - 0.01;
  }

  get magazineIsSeated() {
    return this.magazine?.state === "seated";
  }

  get liveInChamber() {
    return this.round?.kind === "live" && this.round.lift === 1;
  }

  get faultLabel() {
    if (this.jam === "stovepipe") return "Stovepipe";
    if (this.jam === "doubleFeed") return "Double feed";
    if (this.round?.kind === "dud") return "Dud round";
    return null;
  }

  pullTrigger() {
    Object.assign(this.trigger, { wanted: 1, isReleasing: false });
  }

  releaseTrigger() {
    this.trigger.isReleasing = true;
  }

  setSelector(mode) {
    if (mode === this.selector.mode) return;
    this.selector.mode = mode;
    this.emit("selector", { mode });
  }

  cycleSelector(direction = 1) {
    const index = SELECTOR_ORDER.indexOf(this.selector.mode);
    this.setSelector(SELECTOR_ORDER[(index + direction + SELECTOR_ORDER.length) % SELECTOR_ORDER.length]);
  }

  holdHandle(travel, speed = 4000) {
    this.handle.wanted = Math.min(Math.max(travel, 0), this.limits.travel);
    this.handle.speed = speed;
    this.handle.isReleasing = false;
  }

  releaseHandle() {
    this.handle.isReleasing = this.handle.wanted !== null;
  }

  pressBoltRelease() {
    this.stop.released = 0.12;
    this.emit("boltReleasePressed");
  }

  holdBoltCatch(isHeld) {
    this.stop.held = isHeld;
  }

  pressMagazineRelease() {
    this.emit("magazineReleasePressed");
    if (this.magazineIsSeated) Object.assign(this.magazine, { state: "falling", speed: 0 });
  }

  insertMagazine(rounds = MAGAZINE_CAPACITY) {
    if (this.magazine) return;
    this.magazine = this.freshMagazine(rounds, "inserting");
  }

  holdMagazine(slide) {
    if (!this.magazine) return;
    if (this.magazine.state === "seated" && slide > 2) this.emit("magazineReleasePressed");
    this.magazine.state = "held";
    this.magazine.wanted = Math.min(Math.max(slide, 0), this.limits.magazine);
    this.magazine.isReleasing = false;
  }

  releaseMagazine() {
    if (this.magazine?.state === "held") this.magazine.isReleasing = true;
  }

  toggleCover() {
    this.cover.wanted = this.cover.wanted > 0 ? 0 : 1;
    this.emit(this.cover.wanted > 0 ? "coverOpen" : "coverClose");
  }

  toggleStockFold() {
    this.stock.wantedFold = this.stock.wantedFold > 0 ? 0 : 1;
    this.emit("stock");
  }

  setStockSlide(slide) {
    const nearest = this.limits.stockSlides.reduce((best, option) => (Math.abs(option - slide) < Math.abs(best - slide) ? option : best));
    if (nearest !== this.stock.wantedSlide) this.emit("stock");
    this.stock.wantedSlide = nearest;
  }

  stepStock() {
    const options = this.limits.stockSlides;
    this.setStockSlide(options[(options.indexOf(this.stock.wantedSlide) + 1) % options.length]);
  }

  armFault(kind) {
    this.pendingFault = kind;
  }

  enqueue(...stages) {
    if (this.isBusy) return false;
    this.queue = stages.flat().map((stage) => ({ elapsed: 0, started: false, ...stage }));
    return true;
  }

  pause(seconds) {
    return { until: (elapsed) => elapsed >= seconds };
  }

  chargeStages() {
    return [
      { start: () => this.holdHandle(this.limits.travel, HAND_SPEED), until: () => this.handle.travel >= this.limits.travel },
      this.pause(0.07),
      { start: () => this.releaseHandle(), until: () => this.handle.travel === 0 && this.carrier.speed === 0 },
    ];
  }

  dropStages() {
    if (!this.magazine) return [];
    return [{ start: () => this.pressMagazineRelease(), until: () => !this.magazine }, this.pause(0.22)];
  }

  insertStages() {
    return [{ start: () => this.insertMagazine(), until: () => this.magazineIsSeated }, this.pause(0.18)];
  }

  charge() {
    return this.enqueue(this.chargeStages());
  }

  lockOpen() {
    return this.enqueue(
      { start: () => this.holdBoltCatch(true), until: () => true },
      this.chargeStages(),
      { start: () => this.holdBoltCatch(false), until: () => true },
    );
  }

  reload() {
    if (this.jam) return this.clearFault();
    const finish = this.isHeldOpen
      ? [{ start: () => this.pressBoltRelease(), until: (elapsed) => elapsed > 0.1 && this.carrier.speed === 0 }]
      : this.round ? [] : this.chargeStages();
    return this.enqueue(this.dropStages(), this.insertStages(), finish);
  }

  unload() {
    return this.enqueue(this.dropStages(), this.chargeStages());
  }

  clearFault() {
    if (this.jam === "doubleFeed") {
      return this.enqueue(this.dropStages(), this.chargeStages(), this.pause(0.1), this.chargeStages(), this.insertStages(), this.chargeStages());
    }
    return this.enqueue(this.chargeStages());
  }

  advance(seconds) {
    this.accumulator += seconds;
    while (this.accumulator >= STEP) {
      this.accumulator -= STEP;
      this.step(STEP);
    }
  }

  step(h) {
    this.time += h;
    this.runQueue(h);
    this.moveTrigger(h);
    this.moveHandle(h);
    const before = this.boltTravel;
    this.moveCarrier(h);
    this.handleRound(before, this.boltTravel);
    this.moveHammer(h);
    this.moveStop(h);
    this.moveMagazine(h);
    this.moveFurniture(h);
    this.moveBullets(h);
  }

  runQueue(h) {
    const stage = this.queue[0];
    if (!stage) return;
    if (!stage.started) {
      stage.started = true;
      stage.start?.();
    }
    stage.elapsed += h;
    if (stage.until(stage.elapsed)) this.queue.shift();
  }

  moveTrigger(h) {
    const furthest = this.selector.mode === "safe" ? SAFE_TRIGGER_TRAVEL : 1;
    const { trigger } = this;
    const target = Math.min(trigger.wanted, furthest);
    trigger.pull = approach(trigger.pull, target, TRIGGER_RATE * h);
    if (trigger.isReleasing && trigger.pull === target) Object.assign(trigger, { wanted: 0, isReleasing: false });
  }

  moveHandle(h) {
    const { handle, carrier } = this;
    const before = handle.travel;
    if (handle.wanted === null) {
      const furthest = this.isHeldOpen ? handle.travel : Math.min(handle.travel, carrier.travel);
      handle.travel = Math.max(Math.min(handle.travel - HANDLE_RETURN_SPEED * h, furthest), 0);
    } else {
      handle.travel = approach(handle.travel, handle.wanted, handle.speed * h);
      if (before < this.limits.travel && handle.travel === this.limits.travel) this.emit("handleRear");
      if (before === 0 && handle.travel > 0) this.emit("handlePull");
      if (handle.isReleasing && handle.travel === handle.wanted) Object.assign(handle, { wanted: null, isReleasing: false });
    }
  }

  carrierStop() {
    if (this.jam === "stovepipe") return STOVEPIPE_CARRIER_STOP;
    if (this.jam === "doubleFeed") return DOUBLE_FEED_CARRIER_STOP;
    return this.stop.raised ? this.limits.heldOpen : 0;
  }

  moveCarrier(h) {
    const { carrier } = this;
    if (carrier.gasIn !== null) {
      carrier.gasIn -= h;
      if (carrier.gasIn <= 0) {
        carrier.gasIn = null;
        carrier.speed = RECOIL_SPEED;
        this.emit("unlock");
      }
    }
    const before = carrier.travel;
    if (before > 0 || carrier.speed > 0) carrier.speed -= RETURN_ACCELERATION * h;
    carrier.travel += carrier.speed * h;
    const front = Math.max(this.handle.wanted === null ? 0 : this.handle.travel, before >= this.carrierStop() ? this.carrierStop() : 0);
    if (carrier.travel <= front) {
      const impact = -carrier.speed;
      carrier.travel = front;
      carrier.speed = 0;
      if (impact > 400 && before > front) this.emit(front === 0 ? "boltClosed" : "boltStopped", { impact });
    }
    if (carrier.travel >= this.limits.travel) {
      carrier.travel = this.limits.travel;
      if (carrier.speed > 400) this.emit("boltRear", { impact: carrier.speed });
      carrier.speed = -carrier.speed * BUFFER_RESTITUTION;
    }
    if (carrier.travel > 5 && this.cover.wanted === 0) {
      this.cover.wanted = 1;
      this.emit("coverOpen");
    }
  }

  handleRound(before, now) {
    const isOpening = now > before;
    const isClosing = now < before;
    if (this.jam && this.carrier.travel >= JAM_CLEAR_TRAVEL) this.clearJam();
    if (this.round) {
      if (isOpening) this.extractRound(before, now);
      else if (isClosing && this.round.lift < 1) this.round.lift = Math.max(this.round.lift, Math.min(1, (STRIP_BOLT_TRAVEL - now) / (STRIP_BOLT_TRAVEL - 3)));
      if (this.round && now === 0) this.round.lift = 1;
    } else if (isClosing && before > STRIP_BOLT_TRAVEL && now <= STRIP_BOLT_TRAVEL && this.magazineIsSeated && this.magazine.rounds > 0 && this.jam !== "stovepipe") {
      this.round = { kind: "live", lift: 0, serial: this.magazine.rounds };
      this.magazine.rounds -= 1;
      this.magazine.settle = 1;
      this.emit("strip");
      if (this.stuckCase) this.jam = "doubleFeed";
    } else if (now === 0 && this.stuckCase) {
      this.round = { kind: "spent", lift: 1, serial: 0 };
      this.stuckCase = false;
    }
  }

  extractRound(before, now) {
    const { round } = this;
    if (round.kind === "spent" && this.pendingFault === "doubleFeed" && before === 0) {
      this.stuckCase = true;
      this.pendingFault = null;
      this.round = null;
      return;
    }
    if (round.lift < 1) {
      if (now < RETURN_TO_MAGAZINE_TRAVEL || this.jam) return;
      if (this.magazineIsSeated) this.magazine.rounds += 1;
      else this.emit("eject", { kind: round.kind, falls: true });
      this.round = null;
      return;
    }
    if (now < (round.kind === "spent" ? EJECT_SPENT_TRAVEL : EJECT_LIVE_TRAVEL)) return;
    this.round = null;
    if (round.kind === "spent" && this.pendingFault === "stovepipe") {
      this.pendingFault = null;
      this.jam = "stovepipe";
      return;
    }
    this.emit("eject", { kind: round.kind, speed: this.carrier.speed });
  }

  clearJam() {
    if (this.handle.travel < JAM_CLEAR_TRAVEL) return;
    if (this.jam === "stovepipe") {
      this.jam = null;
      this.emit("eject", { kind: "spent", speed: 900 });
    } else if (!this.magazine) {
      this.jam = null;
      this.round = null;
      this.emit("eject", { kind: "live", falls: true });
    }
  }

  followAngle() {
    const { travel } = this.carrier;
    const index = Math.min(Math.floor(travel), this.hammerFollow.length - 2);
    const share = Math.min(travel - index, 1);
    return this.hammerFollow[index] * (1 - share) + this.hammerFollow[index + 1] * share;
  }

  moveHammer(h) {
    const { hammer, trigger, carrier, selector } = this;
    const pushed = this.followAngle();
    if (hammer.sear === "disconnector" && trigger.pull < TRIGGER_RESET) {
      hammer.sear = "cocked";
      this.emit("triggerReset");
    }
    if (hammer.sear === "cocked" && trigger.pull > TRIGGER_BREAK && carrier.travel === 0 && carrier.gasIn === null && selector.mode !== "safe") {
      hammer.sear = "falling";
      hammer.speed = 0;
      this.emit("sear");
    }
    if (hammer.sear === "falling") {
      hammer.speed += HAMMER_ACCELERATION * h;
      hammer.angle = Math.max(hammer.angle - hammer.speed * h, pushed);
      if (hammer.angle === 0) {
        hammer.sear = "down";
        this.strike();
      }
    }
    if (hammer.sear === "down") {
      hammer.angle = Math.max(hammer.angle, pushed);
      if (hammer.angle >= this.limits.hammerCocked) {
        hammer.sear = trigger.pull > TRIGGER_RESET && selector.mode === "semi" ? "disconnector" : "cocked";
      }
    } else if (hammer.sear !== "falling") {
      hammer.angle = Math.max(this.limits.hammerCocked, pushed);
    }
  }

  strike() {
    if (!this.liveInChamber) {
      this.emit("dryFire");
      return;
    }
    if (this.pendingFault === "dud") {
      this.pendingFault = null;
      this.round.kind = "dud";
      this.emit("dryFire");
      return;
    }
    this.round.kind = "spent";
    this.carrier.gasIn = GAS_DELAY;
    this.shots += 1;
    this.bullets.push({ x: this.chamberHead + 14, speed: 0 });
    this.emit("fire", { shot: this.shots });
  }

  moveStop(h) {
    const { stop, carrier } = this;
    stop.released = Math.max(stop.released - h, 0);
    const isPushed = stop.held || (this.magazineIsSeated && this.magazine.rounds === 0 && !this.jam);
    if (stop.released > 0) stop.raised = false;
    else if (isPushed && carrier.travel > this.limits.heldOpen) stop.raised = true;
    else if (stop.raised && !isPushed && carrier.travel > this.limits.heldOpen + 0.5) stop.raised = false;
    stop.rise = approach(stop.rise, stop.raised ? 1 : 0, h / 0.004);
  }

  moveMagazine(h) {
    const { magazine } = this;
    if (!magazine) return;
    magazine.settle = Math.max(magazine.settle - STACK_SETTLE_RATE * h, 0);
    if (magazine.state === "held") {
      magazine.slide = approach(magazine.slide, magazine.wanted, 3000 * h);
      if (magazine.isReleasing && magazine.slide === magazine.wanted) Object.assign(magazine, { state: magazine.slide < MAGAZINE_SEAT ? "inserting" : "falling", speed: 0, isReleasing: false });
    }
    if (magazine.state === "falling") {
      magazine.speed += GRAVITY * h;
      magazine.slide += magazine.speed * h;
      if (magazine.slide > MAGAZINE_DETACH) {
        this.emit("magazineDropped", { rounds: magazine.rounds, slide: magazine.slide, speed: magazine.speed });
        this.magazine = null;
      }
    }
    if (magazine.state === "inserting") {
      magazine.slide = Math.max(magazine.slide - INSERT_SPEED * h, 0);
      if (magazine.slide === 0) {
        magazine.state = "seated";
        this.emit("magazineSeated");
      }
    }
  }

  moveFurniture(h) {
    const { selector, cover, stock, limits } = this;
    selector.angle = approach(selector.angle, SELECTOR_ORDER.indexOf(selector.mode) * 90, h * 1400);
    cover.angle = approach(cover.angle, cover.wanted, h / (cover.wanted ? 0.035 : 0.14));
    stock.slide = approach(stock.slide, stock.wantedSlide, h * 180);
    const isMoving = stock.fold !== stock.wantedFold;
    stock.lift = isMoving || stock.fold > 0 ? approach(stock.lift, limits.stockLift, h * 16) : approach(stock.lift, 0, h * 16);
    if (isMoving && stock.lift === limits.stockLift) stock.fold = approach(stock.fold, stock.wantedFold, h / 0.65);
  }

  moveBullets(h) {
    for (const bullet of this.bullets) {
      if (bullet.x < MUZZLE_X) bullet.speed += BULLET_ACCELERATION * h;
      const before = bullet.x;
      bullet.x += bullet.speed * h;
      if (before < MUZZLE_X && bullet.x >= MUZZLE_X) this.emit("muzzle");
    }
    this.bullets = this.bullets.filter((bullet) => bullet.x < BULLET_RANGE);
  }
}
