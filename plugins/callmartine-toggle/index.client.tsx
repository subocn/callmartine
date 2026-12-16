import { useEffect, useState } from "react";
import type {
  PluginClientContext,
  PluginComposerItemProps,
  PluginComposerPillItemProps,
  PluginIconProps,
  PluginScreenProps,
  PluginSidebarItemProps,
} from "@getpaseo/plugin/client";
import { useComposer, useRpc } from "@getpaseo/plugin/client";
import {
  ComposerPill,
  Icon,
  SettingsSection,
  SettingsSwitch,
  SidebarRow,
  Toggle,
} from "@getpaseo/plugin/client/ui";
import { getStateRpc, toggleRpc } from "./shared/toggle";
import { getEnabled, publishEnabled, subscribeEnabled } from "./client/store";

/** Callmartine mode plus a flip helper, shared by every surface below. */
function useCallmartineState() {
  const getState = useRpc(getStateRpc);
  const toggle = useRpc(toggleRpc);
  const [enabled, setEnabled] = useState<boolean | null>(getEnabled);
  const [busy, setBusy] = useState(false);

  // Every surface stays on the same value, whichever one flips it.
  useEffect(() => subscribeEnabled(setEnabled), []);

  useEffect(() => {
    let cancelled = false;
    getState({})
      .then((state) => {
        if (!cancelled) publishEnabled(state.enabled);
      })
      .catch(() => {
        if (!cancelled) publishEnabled(false);
      });
    return () => {
      cancelled = true;
    };
  }, [getState]);

  const flip = async () => {
    if (busy) return;
    setBusy(true);
    try {
      const state = await toggle({});
      publishEnabled(state.enabled);
    } catch {
      // keep the last known state; the host reports RPC failures
    } finally {
      setBusy(false);
    }
  };

  const label =
    enabled === null ? "Callmartine" : enabled ? "Callmartine: 开启" : "Callmartine: 关闭";

  return { enabled, busy, flip, label };
}

/**
 * Desktop: composer control, inline next to the model, mode, and
 * auto-accept controls.
 */
function CallmartineComposerToggle({ layout }: PluginComposerItemProps) {
  const { enabled, busy, flip, label } = useCallmartineState();
  const composer = useComposer();
  // On compact layouts the pill above the composer carries the toggle once an
  // agent exists. A draft has no agent yet, so no pill mounts; keep the item in
  // the draft's overflow sheet instead of hiding it too.
  if (layout.compact && composer.context === "agent") return null;
  return (
    <Toggle
      title={label}
      icon="Sparkles"
      value={enabled === true}
      disabled={busy || enabled === null}
      onValueChange={flip}
    />
  );
}

/**
 * Phone: a labelled pill right above the composer input (the lowest
 * visible spot; composer controls themselves hide in a sheet there).
 * The sparkle icon is highlighted when Callmartine is on.
 */
function CallmartineComposerPill({ layout, theme }: PluginComposerPillItemProps) {
  const { enabled, busy, flip, label } = useCallmartineState();
  if (!layout.compact) return null;
  const on = enabled === true;
  const StateIcon = ({ size }: PluginIconProps) => (
    <Icon
      name="Sparkles"
      size={size}
      color={on ? theme.colors.accent : theme.colors.foregroundMuted}
    />
  );
  return (
    <ComposerPill
      icon={StateIcon}
      label={label}
      title="点按切换 Callmartine 常驻模式"
      disabled={busy || enabled === null}
      onPress={flip}
    />
  );
}

/** Full screen with a labelled switch, reachable from the sidebar. */
function CallmartineScreen(_props: PluginScreenProps) {
  const { enabled, busy, flip } = useCallmartineState();
  return (
    <SettingsSection title="Callmartine">
      <SettingsSwitch
        label="常驻模式"
        hint="开启后, 每轮对话默认加载 callmartine skill"
        value={enabled === true}
        disabled={busy || enabled === null}
        onValueChange={flip}
      />
    </SettingsSection>
  );
}

/** Sidebar entry that opens the Callmartine screen. */
function CallmartineSidebarItem({ currentScreen, openScreen }: PluginSidebarItemProps) {
  return (
    <SidebarRow
      icon="Sparkles"
      label="Callmartine"
      active={currentScreen?.screenId === "callmartine"}
      onPress={() => openScreen({ screenId: "callmartine" })}
    />
  );
}

export default function contribute(client: PluginClientContext) {
  if (typeof client.addComposerItem === "function") {
    client.addComposerItem({ id: "callmartine", Component: CallmartineComposerToggle });
  }
  if (typeof client.addComposerPillItem === "function") {
    client.addComposerPillItem({
      id: "callmartine",
      title: "Callmartine",
      Component: CallmartineComposerPill,
    });
  }
  if (typeof client.addScreen === "function") {
    client.addScreen({ id: "callmartine", title: "Callmartine", Component: CallmartineScreen });
  }
  if (typeof client.addSidebarHeaderItem === "function") {
    client.addSidebarHeaderItem({
      id: "callmartine",
      title: "Callmartine",
      Component: CallmartineSidebarItem,
    });
  }
  return () => {};
}
