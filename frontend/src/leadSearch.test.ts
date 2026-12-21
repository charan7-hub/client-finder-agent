import {describe, expect, it} from "vitest";
import {matchesLeadSearch} from "./leadSearch";

describe("lead search", () => {
  const lead = {company: "Harbour Hotel", contact: "Alex", industry: "Hospitality"};
  it.each(["harbour", " ALEX ", "hospitality", ""])("matches %s", query => {
    expect(matchesLeadSearch(lead, query)).toBe(true);
  });
  it("excludes unrelated searches", () => {
    expect(matchesLeadSearch(lead, "manufacturing")).toBe(false);
  });
});
