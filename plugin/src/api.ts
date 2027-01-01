import { callable } from "@decky/api";

export interface ProfileOptions {
  flags?: Record<string, boolean>;
  dev_name?: string;
  instance_recv_bps_limit?: number | "";
  multi_thread_count?: number | "";
  relay_network_whitelist?: string[];
  proxy_cidrs?: string[];
  listener_urls?: string[];
  exit_nodes?: string[];
  routes?: string[];
  mapped_listeners?: string[];
}

export interface Profile {
  id: string;
  name: string;
  network_name: string;
  hostname: string;
  ipv4: string;
  dhcp: boolean;
  location: string;
  disable_p2p: boolean;
  enable_exit_node: boolean;
  socks5_port: string | number;
  mtu: string | number;
  advanced: string;
  options?: ProfileOptions;
  has_secret: boolean;
  toml_exists: boolean;
}

export type ProfileDraft = Omit<Profile, "has_secret" | "toml_exists"> & {
  network_secret?: string;
};

export interface CoreStatus {
  running: boolean;
  profile_id: string | null;
  profile_name: string | null;
  version: string;
  bin_available: boolean;
  ipv4: string;
  peer_count: number;
  rpc_ok: boolean;
  rpc_portal: string;
  started_at: number | null;
  uptime_s: number;
  last_error: string;
  autostart_id: string | null;
  watchdog_enabled: boolean;
  profiles_count: number;
  bin_state: "idle" | "downloading" | "done" | "error";
  bin_error: string;
  bin_version: string;
  bin_update_available: boolean;
}

export interface Peer {
  hostname: string;
  ip: string;
  latency_ms: number | null;
  connection: "p2p" | "relay";
  cost: string;
  via_hop: string;
  tunnel_proto: string;
  loss_rate: string;
  rx_bytes: string;
  tx_bytes: string;
  version: string;
}

export type ApiResult<T> = ({ ok: true } & T) | { ok: false; error?: string };

const listProfiles = callable<[], ApiResult<{ profiles: Profile[] }>>("list_profiles");
const loadProfile = callable<[profile_id: string], ApiResult<{ profile: Profile }>>("load_profile");
const saveProfile = callable<[payload: Partial<ProfileDraft>], ApiResult<{ profile: Profile }>>("save_profile");
const deleteProfile = callable<[profile_id: string], ApiResult<{}>>("delete_profile");
const coreStatus = callable<[], ApiResult<{ status: CoreStatus }>>("core_status");
const peerTable = callable<[], ApiResult<{ peers: Peer[] }>>("peer_table");
const start = callable<[profile_id: string], ApiResult<{ pid?: number }>>("start");
const stop = callable<[], ApiResult<{ stopped: boolean }>>("stop");
const setAutostart = callable<[profile_id: string | null], ApiResult<{ autostart_id: string | null }>>("set_autostart");
const setWatchdog = callable<[enabled: boolean], ApiResult<{ watchdog_enabled: boolean }>>("set_watchdog");
const getLog = callable<[], ApiResult<{ log: string }>>("get_log");
const installCore = callable<[], ApiResult<{ bin_state: string; version: string }>>("install_core");

export const api = {
  listProfiles,
  loadProfile,
  saveProfile,
  deleteProfile,
  coreStatus,
  peerTable,
  start,
  stop,
  setAutostart,
  setWatchdog,
  getLog,
  installCore,
};
