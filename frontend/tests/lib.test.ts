import { api, ApiError } from "../src/lib/api";
import { checkInput, lineCount, MAX_BYTES, MAX_LINES } from "../src/lib/limits";
import { parse } from "../src/lib/router";
import { envelope, serve } from "./fixtures";

afterEach(() => vi.unstubAllGlobals());

describe("input limits mirror the server defaults", () => {
  it("accepts a normal file", () => {
    expect(checkInput("A.sol", "pragma solidity ^0.8.0;\ncontract A {}\n")).toBeNull();
  });
  it("rejects wrong extension, folders, empty and long names", () => {
    expect(checkInput("A.txt", "x")).toMatch(/\.sol/);
    expect(checkInput("dir/A.sol", "x")).toMatch(/folders/);
    expect(checkInput("", "x")).toMatch(/file name/);
    expect(checkInput("a".repeat(252) + ".sol", "x")).toMatch(/255/);
    expect(checkInput("A.sol", "   \n")).toMatch(/Paste/);
  });
  it("blocks one byte over the limit, in UTF-8 bytes not characters", () => {
    expect(checkInput("A.sol", "a".repeat(MAX_BYTES))).toBeNull();
    expect(checkInput("A.sol", "a".repeat(MAX_BYTES + 1))).toMatch(/bytes/);
    expect(checkInput("A.sol", "é".repeat(MAX_BYTES / 2 + 1))).toMatch(/bytes/);
  });
  it("blocks one line over the limit", () => {
    expect(checkInput("A.sol", "x\n".repeat(MAX_LINES))).toBeNull();
    expect(checkInput("A.sol", "x\n".repeat(MAX_LINES + 1))).toMatch(/lines/);
    expect(lineCount("a\nb")).toBe(2);
    expect(lineCount("")).toBe(0);
  });
});

describe("routing", () => {
  it("parses every page and rejects unknown paths", () => {
    expect(parse("")).toEqual({ page: "scan" });
    expect(parse("#/results/abc")).toEqual({ page: "result", id: "abc" });
    expect(parse("#/benchmark")).toEqual({ page: "benchmark" });
    expect(parse("#/recommendations")).toEqual({ page: "recommendations" });
    expect(parse("#/about")).toEqual({ page: "about" });
    expect(parse("#/nope")).toEqual({ page: "missing" });
  });
});

describe("api client", () => {
  it("turns an error envelope into an ApiError with code and request ID", async () => {
    serve({ "GET /benchmark": { status: 404, body: envelope("BENCHMARK_UNAVAILABLE", "none") } });
    const err = await api.benchmark().catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err).toMatchObject({ status: 404, code: "BENCHMARK_UNAVAILABLE", requestId: "req-123" });
  });
  it("reports a network failure as status 0", async () => {
    serve({ "GET /health": { reject: true } });
    await expect(api.health()).rejects.toMatchObject({ status: 0, code: "NETWORK" });
  });
  it("posts the name and source as JSON", async () => {
    const calls = serve({ "POST /scan": { body: { scan_id: "x" } } });
    await api.scan("A.sol", "src");
    expect(JSON.parse(String(calls[0].init?.body))).toEqual({ name: "A.sol", source: "src" });
  });
  it("encodes IDs in report URLs", () => {
    expect(api.reportUrl("a/b", "pdf")).toBe("/results/a%2Fb/report?format=pdf");
  });
});
