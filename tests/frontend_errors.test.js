import test from "node:test";
import assert from "node:assert/strict";
import { APIError, errorMessage } from "../src/errors.js";

test("acquisition codes have distinct useful messages", () => {
  const blocked = errorMessage({ code: "LETTERBOXD_BLOCKED" });
  assert.match(blocked, /access challenge/);
  assert.match(blocked, /may still be public/);
  assert.match(errorMessage({ code: "PRIVATE_PROFILE" }), /private access/);
  assert.match(
    errorMessage({ code: "LETTERBOXD_CHANGED" }),
    /format may have changed/,
  );
  assert.match(
    errorMessage({ code: "PROFILE_NOT_FOUND" }),
    /could not be found/,
  );
  assert.notEqual(blocked, errorMessage({ code: "PRIVATE_PROFILE" }));
});

test("empty-year details and error code survive mapping", () => {
  const error = new APIError({
    code: "NO_DIARY_ENTRIES",
    message: "No diary entries found for 2026. Available years: 2025.",
  });
  assert.equal(error.code, "NO_DIARY_ENTRIES");
  assert.match(error.message, /2025/);
  assert.notEqual(error.message, "[object Object]");
});

test("old strings and missing responses remain readable", () => {
  assert.equal(errorMessage("legacy message"), "legacy message");
  assert.match(errorMessage(null), /server is unavailable/);
  assert.match(
    errorMessage({ code: "INTERNAL_ERROR", message: "raw traceback" }),
    /could not assemble/,
  );
});


test("missing browser has a specific setup error", () => {
  const error = new APIError({code: "BROWSER_UNAVAILABLE"});
  assert.equal(error.code, "BROWSER_UNAVAILABLE");
  assert.match(error.message, /browser could not start/);
  assert.doesNotMatch(error.message, /assemble/);
});
