import assert from "node:assert/strict";
import test from "node:test";
import { compareFitSessions, getFitReport, saveSelectedFrames } from "../lib/api.ts";

test("encodes comparison parameters and keeps partial results", async (t) => {
  const expected = { differences: { torsoAngle: { before: 0, after: 12, change: 12 } } };
  t.mock.method(globalThis, "fetch", async (url, options) => {
    assert.equal(new URL(url).searchParams.get("beforeFitId"), "fit_a&b");
    assert.equal(options.cache, "no-store");
    return Response.json(expected);
  });
  assert.deepEqual(await compareFitSessions("fit_a&b", "fit_c"), expected);
});

test("rejects unsafe session paths before making a request", async (t) => {
  const request = t.mock.method(globalThis, "fetch", async () => Response.json({}));
  await assert.rejects(getFitReport("../other"), /fit ID/);
  assert.equal(request.mock.callCount(), 0);
});

test("surfaces API messages without internal details", async (t) => {
  t.mock.method(globalThis, "fetch", async () => Response.json(
    { error: { code: "REPORT_NOT_FOUND", message: "Run analysis again." } }, { status: 404 }
  ));
  await assert.rejects(getFitReport("fit_test"), { message: "Run analysis again." });
});

test("handles a non-JSON success response", async (t) => {
  t.mock.method(globalThis, "fetch", async () => new Response("<html>"));
  await assert.rejects(getFitReport("fit_test"), /unexpected response/);
});

test("submits all three manual roles", async (t) => {
  const roles = { bottomFrameId: "frame_001", topFrameId: "frame_002", stableFrameId: "frame_003" };
  t.mock.method(globalThis, "fetch", async (url, options) => {
    assert.equal(new URL(url).pathname, "/fits/fit_test/selected-frames");
    assert.equal(options.method, "POST");
    assert.deepEqual(JSON.parse(options.body), roles);
    return Response.json({status: "frames_selected"});
  });
  assert.equal((await saveSelectedFrames("fit_test", roles)).status, "frames_selected");
});
