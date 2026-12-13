// @vitest-environment jsdom
import { describe, expect, it, vi } from "vitest";
import { mount } from "@vue/test-utils";
import ItemCard from "@/components/ItemCard.vue";
import CommandPalette from "@/components/CommandPalette.vue";
import type { Item, PaletteCommand } from "@/types";

const item: Item = {
  uid: "u1",
  kind: "jobs_az",
  title: "Frontend Developer",
  url: "https://example.com/job",
  source: "TestSource",
  source_url: "https://example.com",
  company: "ACME",
  location: "Baku",
  published: "2026-12-13 10:00",
  is_new: 1,
};

describe("ItemCard", () => {
  it("renders title, source link and az kind label", () => {
    const wrapper = mount(ItemCard, { props: { item, starred: false } });
    expect(wrapper.text()).toContain("Frontend Developer");
    expect(wrapper.text()).toContain("İş · AZ");
    expect(wrapper.find("a[href='https://example.com/job']").exists()).toBe(true);
  });

  it("emits toggle-star and cycle-status", async () => {
    const wrapper = mount(ItemCard, { props: { item, starred: false } });
    await wrapper.find(".star").trigger("click");
    await wrapper.find(".status-btn").trigger("click");
    expect(wrapper.emitted("toggle-star")?.[0]?.[0]).toMatchObject({ uid: "u1" });
    expect(wrapper.emitted("cycle-status")?.length).toBe(1);
  });

  it("shows starred state", () => {
    const wrapper = mount(ItemCard, { props: { item, starred: true } });
    expect(wrapper.find(".star").text()).toBe("★");
  });
});

describe("CommandPalette", () => {
  const commands: PaletteCommand[] = [
    { label: "🏠 Ana", action: vi.fn() },
    { label: "✈️ Xaricdə iş", action: vi.fn() },
  ];

  it("filters commands by query", async () => {
    const wrapper = mount(CommandPalette, { props: { open: true, commands } });
    await wrapper.find(".palette-input").setValue("Xaricdə");
    expect(wrapper.findAll(".palette-item")).toHaveLength(1);
    expect(wrapper.find(".palette-item").text()).toContain("Xaricdə");
  });

  it("runs selected command on Enter", async () => {
    const wrapper = mount(CommandPalette, { props: { open: true, commands } });
    await wrapper.find(".palette-input").trigger("keydown", { key: "Enter" });
    expect(wrapper.emitted("run")?.length).toBe(1);
  });

  it("closes on Escape", async () => {
    const wrapper = mount(CommandPalette, { props: { open: true, commands } });
    await wrapper.find(".palette-input").trigger("keydown", { key: "Escape" });
    expect(wrapper.emitted("close")?.length).toBe(1);
  });

  it("renders nothing when closed", () => {
    const wrapper = mount(CommandPalette, { props: { open: false, commands } });
    expect(wrapper.find(".palette-box").exists()).toBe(false);
  });
});
