import React, { useCallback, useEffect, useRef, useState } from "react";
import { PanelSection, PanelSectionRow, Field, showModal } from "@decky/ui";
import { toaster } from "@decky/api";
import { api, CoreStatus, Peer, Profile, ProfileDraft } from "./api";
import { StatusSection } from "./StatusSection";
import { PeerSection } from "./PeerSection";
import { ProfileManagerModal } from "./ProfileManagerModal";

const POLL_MS = 3000;

export function App() {
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [status, setStatus] = useState<CoreStatus | null>(null);
  const [peers, setPeers] = useState<Peer[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const profilesRef = useRef<Profile[]>([]);
  const statusRef = useRef<CoreStatus | null>(null);
  const selectedRef = useRef("");
  profilesRef.current = profiles;
  statusRef.current = status;
  selectedRef.current = selectedId;

  const fail = useCallback((res: { ok: boolean; error?: string }) => {
    const msg = res.error || "操作失败";
    setErrorMsg(msg);
    try {
      toaster.toast({ title: "Decky Easytier", body: msg });
    } catch (e) {
      /* 非 decky 环境下忽略 */
    }
  }, []);

  const refreshStatus = useCallback(async () => {
    const res = await api.coreStatus();
    if (!res.ok) {
      fail(res);
      return null;
    }
    setStatus(res.status);
    setErrorMsg("");
    return res.status;
  }, [fail]);

  const refreshPeers = useCallback(async (running: boolean) => {
    if (!running) {
      setPeers([]);
      return;
    }
    const res = await api.peerTable();
    if (res.ok) setPeers(res.peers);
    else fail(res);
  }, [fail]);

  const loadProfiles = useCallback(async (): Promise<Profile[]> => {
    const res = await api.listProfiles();
    if (!res.ok) {
      fail(res);
      return [];
    }
    setProfiles(res.profiles);
    setSelectedId((current) =>
      current && res.profiles.some((p) => p.id === current)
        ? current
        : res.profiles[0]?.id || ""
    );
    return res.profiles;
  }, [fail]);

  useEffect(() => {
    let alive = true;
    (async () => {
      const list = await loadProfiles();
      const s = await refreshStatus();
      if (!alive) return;
      if (!selectedRef.current && list.length) setSelectedId(list[0].id);
      await refreshPeers(!!s?.running);
    })();
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (selectedId || !status) return;
    const fallback = status.profile_id || status.autostart_id;
    if (fallback) setSelectedId(fallback);
  }, [status, selectedId]);

  useEffect(() => {
    let timer: ReturnType<typeof setInterval> | null = null;
    let polling = false;
    const tick = async () => {
      if (polling) return;
      polling = true;
      try {
        const s = await refreshStatus();
        await refreshPeers(!!s?.running);
      } finally {
        polling = false;
      }
    };
    const start = () => {
      if (timer) return;
      timer = setInterval(tick, POLL_MS);
    };
    const stop = () => {
      if (timer) {
        clearInterval(timer);
        timer = null;
      }
    };
    const onVisibility = () => {
      if (document.visibilityState === "hidden") stop();
      else {
        void tick();
        start();
      }
    };
    start();
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      stop();
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [refreshStatus, refreshPeers]);

  const startProfile = async (id: string) => {
    if (!id) return;
    setBusy(true);
    const res = await api.start(id);
    setBusy(false);
    if (!res.ok) return fail(res);
    const s = await refreshStatus();
    await refreshPeers(!!s?.running);
  };

  const stopCore = async () => {
    setBusy(true);
    const res = await api.stop();
    setBusy(false);
    if (!res.ok) return fail(res);
    await refreshStatus();
    setPeers([]);
  };

  const toggleRunning = async (enabled: boolean) => {
    if (enabled) await startProfile(selectedRef.current);
    else await stopCore();
  };

  const selectProfile = async (id: string) => {
    setSelectedId(id);
    if (statusRef.current?.running && statusRef.current.profile_id !== id && id) {
      await startProfile(id);
    }
  };

  const toggleAutostart = async (enabled: boolean) => {
    setBusy(true);
    const res = await api.setAutostart(enabled ? selectedRef.current : null);
    setBusy(false);
    if (!res.ok) return fail(res);
    await refreshStatus();
  };

  const toggleWatchdog = async (enabled: boolean) => {
    setBusy(true);
    const res = await api.setWatchdog(enabled);
    setBusy(false);
    if (!res.ok) return fail(res);
    await refreshStatus();
  };

  const saveProfile = async (payload: Partial<ProfileDraft>) => {
    setBusy(true);
    const res = await api.saveProfile(payload);
    setBusy(false);
    if (!res.ok) {
      fail(res);
      return false;
    }
    setErrorMsg("");
    const list = await loadProfiles();
    await refreshStatus();
    if (res.profile && !selectedRef.current) setSelectedId(res.profile.id);
    if (!list.some((p) => p.id === res.profile?.id)) setSelectedId(res.profile?.id || "");
    return true;
  };

  const deleteProfile = async (profile: Profile) => {
    setBusy(true);
    const res = await api.deleteProfile(profile.id);
    setBusy(false);
    if (!res.ok) return fail(res);
    await loadProfiles();
    await refreshStatus();
  };

  const installCore = async () => {
    setBusy(true);
    const res = await api.installCore();
    setBusy(false);
    if (!res.ok) return fail(res);
    await refreshStatus();
  };

  const openManager = () =>
    showModal(
      <ProfileManagerModal
        profiles={profilesRef.current}
        status={statusRef.current}
        busy={busy}
        onSave={saveProfile}
        onDelete={deleteProfile}
        onReload={loadProfiles}
      />
    );

  const running = !!status?.running;

  return (
    <>
      {errorMsg ? (
        <PanelSection>
          <PanelSectionRow>
            <Field label={<span style={{ color: "#e0a03a" }}>{errorMsg}</span>} />
          </PanelSectionRow>
        </PanelSection>
      ) : null}

      <StatusSection
        status={status}
        profiles={profiles}
        selectedId={selectedId}
        busy={busy}
        onSelect={selectProfile}
        onToggle={toggleRunning}
        onAutostart={toggleAutostart}
        onWatchdog={toggleWatchdog}
        onManage={openManager}
        onInstallCore={installCore}
      />

      {running ? <PeerSection peers={peers} running={running} /> : null}
    </>
  );
}
