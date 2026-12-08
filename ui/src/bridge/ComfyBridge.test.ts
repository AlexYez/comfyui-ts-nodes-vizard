import { expect, it, vi } from "vitest";
import { ComfyBridge } from "./ComfyBridge";
import type { ComfyExtensionLike } from "../types/comfy";

it("registers a compact graph icon and retains a localized tooltip and command", () => {
  let extension: ComfyExtensionLike | undefined;
  const open = vi.fn();
  new ComfyBridge({ registerExtension: (value) => { extension = value; } }).register({
    setup: vi.fn(), open, resolveClassType: () => null, locale: () => "ru"
  });
  const button = extension!.actionBarButtons![0]!;
  expect(button.label).toBeUndefined();
  expect(button.icon).toBe("pi pi-sitemap");
  expect(button.tooltip).toContain("TS Nodes Wizard — справочник нод");
  button.onClick();
  expect(open).toHaveBeenCalledOnce();
  expect(extension!.commands![0]!.label).toBe("Open TS Nodes Wizard");
});
