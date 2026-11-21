import { describe, expect, it } from "vitest";

import { wardLabel } from "../components/org";
import { fitLabel } from "../components/map/layout";

// DEV-M5-FIX-01 follow-up: the label rules behind the map signs and the ward pickers.

describe("wardLabel", () => {
  it("shows the number once when the ward's name is just its number", () => {
    expect(wardLabel(1, "Ward 1")).toBe("Ward 1");
    expect(wardLabel(10, "  ward  10 ")).toBe("Ward 10"); // same rule as the server: spaces and case do not count
  });

  it("shows number and name when the ward has a name of its own", () => {
    expect(wardLabel(1, "Revision")).toBe("Ward 1: Revision");
    expect(wardLabel(1, "Ward 2")).toBe("Ward 1: Ward 2"); // a different number is a real name
  });

  it("never gives a label that repeats itself", () => {
    for (let number = 1; number <= 12; number += 1) expect(wardLabel(number, `Ward ${number}`)).not.toContain(":");
  });
});

describe("long names on map signs", () => {
  // 142 px is less than the text room of an Upazila sign at desktop width (up to 168 px minus padding)
  it("wraps a long Upazila name to two lines instead of cutting it", () => {
    const label = fitLabel("Personal Management Upazila", 142, 11.5);
    expect(label.cut).toBe(false);
    expect(label.lines).toHaveLength(2);
    expect(label.lines.join(" ")).toBe("Personal Management Upazila");
    expect(label.lines.some((line) => line.includes("…"))).toBe(false);
  });

  it("keeps a short name on one line at full size", () => {
    expect(fitLabel("Study Upazila", 142, 11.5)).toEqual({ lines: ["Study Upazila"], fontSize: 11.5, cut: false });
  });

  it("wraps a long named Ward label without cutting it", () => {
    const text = wardLabel(12, "Entrance Examination Practice");
    const label = fitLabel(text, 160, 11.5);
    expect(label.cut).toBe(false);
    expect(label.lines.join(" ")).toBe("Ward 12: Entrance Examination Practice");
  });
});
