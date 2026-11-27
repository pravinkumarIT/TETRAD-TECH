"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");
const { ProviderError, sendSms, sendOmniCalls } = require("../providers");

test("Fast2SMS normalizes Indian numbers and reports provider success", async () => {
  let request;
  const result = await sendSms({
    apiKey: "test-key",
    numbers: ["+91 98765 43210", "9876543210"],
    message: "Test",
    fetchImpl: async (url, options) => {
      request = { url, options };
      return { ok: true, status: 200, text: async () => '{"return":true}' };
    }
  });

  assert.equal(request.url, "https://www.fast2sms.com/dev/bulkV2");
  assert.equal(request.options.headers.authorization, "test-key");
  assert.equal(JSON.parse(request.options.body).numbers, "9876543210");
  assert.equal(result.ok, true);
});

test("Fast2SMS rejects invalid recipients before making a request", async () => {
  let called = false;
  await assert.rejects(
    sendSms({
      apiKey: "test-key",
      numbers: ["TEST-NUMBER-001"],
      message: "Test",
      fetchImpl: async () => { called = true; }
    }),
    (error) => error instanceof ProviderError && error.status === 400
  );
  assert.equal(called, false);
});

test("Fast2SMS provider rejection is not reported as success", async () => {
  const result = await sendSms({
    apiKey: "test-key",
    numbers: ["9876543210"],
    message: "Test",
    fetchImpl: async () => ({
      ok: true,
      status: 200,
      text: async () => '{"return":false,"message":"invalid key"}'
    })
  });
  assert.equal(result.ok, false);
});

test("provider key and message are required", async () => {
  await assert.rejects(
    sendSms({ apiKey: "", numbers: ["9876543210"], message: "Test" }),
    (error) => error instanceof ProviderError && error.status === 503
  );
  await assert.rejects(
    sendSms({ apiKey: "test-key", numbers: ["9876543210"], message: " " }),
    (error) => error instanceof ProviderError && error.status === 400
  );
});

test("OmniDimension normalizes Indian numbers and reports failed dispatches", async () => {
  let request;
  const result = await sendOmniCalls({
    apiKey: "test-key",
    numbers: ["9876543210"],
    message: "Alert",
    fetchImpl: async (url, options) => {
      request = { url, options };
      return { status: 401, text: async () => "unauthorized" };
    }
  });

  assert.equal(request.url, "https://omnidim.io/api/v1/calls/dispatch");
  assert.equal(request.options.headers.Authorization, "Bearer test-key");
  assert.equal(JSON.parse(request.options.body).to_number, "+919876543210");
  assert.equal(result.ok, false);
});
