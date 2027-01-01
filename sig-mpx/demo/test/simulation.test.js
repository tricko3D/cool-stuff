import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { MAGAZINE_CAPACITY, Simulation } from "../src/simulation.js";

const joints = JSON.parse(readFileSync(new URL("../../model/joints.json", import.meta.url)));
const settle = (sim) => {
  for (let waited = 0; waited < 6; waited += 0.01) {
    sim.advance(0.01);
    if (!sim.isBusy && sim.carrier.speed === 0 && waited > 0.3) return;
  }
  assert.fail("did not settle");
};
const count = (sim, type, kind) => sim.events.filter((event) => event.type === type && (!kind || event.kind === kind)).length;
const tap = (sim) => {
  sim.pullTrigger();
  sim.advance(0.15);
  sim.releaseTrigger();
  sim.advance(0.08);
};
const ready = () => {
  const sim = new Simulation(joints);
  sim.drainEvents();
  return sim;
};

test("semi fires once per pull and needs a trigger reset", () => {
  const sim = ready();
  sim.pullTrigger();
  sim.advance(0.5);
  assert.equal(sim.shots, 1);
  assert.equal(sim.hammer.sear, "disconnector");
  sim.releaseTrigger();
  sim.advance(0.1);
  tap(sim);
  assert.equal(sim.shots, 2);
  assert.equal(count(sim, "eject", "spent"), 2);
  assert.equal(sim.magazine.rounds, MAGAZINE_CAPACITY - 2);
});

test("safe blocks the trigger", () => {
  const sim = ready();
  sim.setSelector("safe");
  tap(sim);
  assert.equal(sim.shots, 0);
  assert.equal(count(sim, "sear"), 0);
});

test("auto runs at 850 rounds per minute until the bolt holds open", () => {
  const sim = ready();
  sim.setSelector("auto");
  sim.pullTrigger();
  sim.advance(4);
  const shots = sim.events.filter((event) => event.type === "fire");
  assert.equal(shots.length, MAGAZINE_CAPACITY + 1);
  const rate = 60 / ((shots.at(-1).time - shots[0].time) / (shots.length - 1));
  assert.ok(Math.abs(rate - 850) < 12, `rate ${rate}`);
  assert.ok(sim.isHeldOpen);
  assert.equal(count(sim, "eject", "spent"), MAGAZINE_CAPACITY + 1);
});

test("tactical reload keeps the chambered round", () => {
  const sim = ready();
  tap(sim);
  sim.reload();
  settle(sim);
  assert.equal(sim.magazine.rounds, MAGAZINE_CAPACITY);
  assert.ok(sim.liveInChamber);
  assert.equal(count(sim, "handlePull"), 0);
});

test("empty reload drops the bolt and chambers", () => {
  const sim = ready();
  sim.setSelector("auto");
  sim.pullTrigger();
  sim.advance(4);
  sim.releaseTrigger();
  sim.reload();
  settle(sim);
  assert.equal(sim.magazine.rounds, MAGAZINE_CAPACITY - 1);
  assert.ok(sim.liveInChamber && !sim.isHeldOpen);
  sim.setSelector("semi");
  tap(sim);
  assert.equal(sim.shots, MAGAZINE_CAPACITY + 2);
});

test("racking a loaded gun ejects a live round", () => {
  const sim = ready();
  sim.charge();
  settle(sim);
  assert.equal(count(sim, "eject", "live"), 1);
  assert.equal(sim.magazine.rounds, MAGAZINE_CAPACITY - 1);
  assert.ok(sim.liveInChamber);
});

test("bolt catch locks open, release closes", () => {
  const sim = ready();
  sim.lockOpen();
  settle(sim);
  assert.ok(sim.isHeldOpen);
  assert.equal(sim.handle.travel, 0);
  sim.pressBoltRelease();
  settle(sim);
  assert.equal(sim.carrier.travel, 0);
  assert.ok(sim.liveInChamber);
});

test("pulling the handle after inserting a magazine releases a held bolt", () => {
  const sim = ready();
  sim.setSelector("auto");
  sim.pullTrigger();
  sim.advance(4);
  sim.releaseTrigger();
  sim.pressMagazineRelease();
  sim.advance(0.5);
  sim.insertMagazine();
  sim.advance(0.6);
  sim.charge();
  settle(sim);
  assert.equal(sim.carrier.travel, 0);
  assert.ok(sim.liveInChamber);
});

test("unload empties the gun and the hammer falls on nothing", () => {
  const sim = ready();
  sim.unload();
  settle(sim);
  assert.equal(sim.magazine, null);
  assert.equal(sim.round, null);
  tap(sim);
  assert.equal(sim.shots, 0);
  assert.equal(count(sim, "dryFire"), 1);
});

test("one round left in the chamber fires without a magazine", () => {
  const sim = ready();
  sim.pressMagazineRelease();
  sim.advance(0.5);
  tap(sim);
  tap(sim);
  assert.equal(sim.shots, 1);
  assert.equal(count(sim, "dryFire"), 1);
  assert.ok(!sim.isHeldOpen);
});

test("a short handle pull returns the round to the chamber", () => {
  const sim = ready();
  sim.holdHandle(20);
  sim.advance(0.1);
  assert.ok(sim.carrier.travel === 20 && sim.round);
  sim.releaseHandle();
  settle(sim);
  assert.ok(sim.liveInChamber);
  assert.equal(sim.magazine.rounds, MAGAZINE_CAPACITY);
});

for (const fault of ["dud", "stovepipe", "doubleFeed"]) {
  test(`${fault} stops the gun and clears`, () => {
    const sim = ready();
    sim.armFault(fault);
    tap(sim);
    assert.ok(sim.faultLabel, "fault is shown");
    const before = sim.shots;
    tap(sim);
    assert.equal(sim.shots, before);
    sim.clearFault();
    settle(sim);
    assert.equal(sim.faultLabel, null);
    assert.ok(sim.liveInChamber);
    tap(sim);
    assert.equal(sim.shots, before + 1);
  });
}

test("magazine pulled by hand falls, or seats when pushed home", () => {
  const sim = ready();
  sim.holdMagazine(6);
  sim.advance(0.05);
  sim.releaseMagazine();
  sim.advance(0.1);
  assert.ok(sim.magazineIsSeated);
  sim.holdMagazine(60);
  sim.advance(0.05);
  sim.releaseMagazine();
  sim.advance(0.5);
  assert.equal(sim.magazine, null);
});

test("stock folds, telescopes and returns", () => {
  const sim = ready();
  sim.stepStock();
  sim.toggleStockFold();
  sim.advance(2);
  assert.equal(sim.stock.slide, 16);
  assert.equal(sim.stock.fold, 1);
  sim.toggleStockFold();
  sim.advance(2);
  assert.equal(sim.stock.fold, 0);
  assert.equal(sim.stock.lift, 0);
});

test("taps and flicks shorter than a frame still count", () => {
  const sim = ready();
  sim.pullTrigger();
  sim.releaseTrigger();
  sim.advance(0.2);
  assert.equal(sim.shots, 1);
  assert.equal(sim.trigger.pull, 0);
  sim.holdHandle(56);
  sim.releaseHandle();
  sim.advance(0.3);
  assert.equal(count(sim, "eject", "live"), 1);
  sim.holdMagazine(80);
  sim.releaseMagazine();
  sim.advance(0.5);
  assert.equal(sim.magazine, null);
});

test("a single tap in auto fires one round", () => {
  const sim = ready();
  sim.setSelector("auto");
  sim.pullTrigger();
  sim.releaseTrigger();
  sim.advance(0.4);
  assert.equal(sim.shots, 1);
});
