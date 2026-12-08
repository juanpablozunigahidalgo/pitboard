/** Fallback roles when the fleet API has not loaded yet. */

import type { FleetAsset } from "./types";

export const MACHINE_ROLE: Record<string, string> = {
  OP20181201: "Haul truck",
  OP20191202: "Haul truck",
  OP20203344: "Haul truck",
  OP20170411: "Hydraulic shovel",
  OP20160508: "Hydraulic excavator",
  OP20210615: "Blast-hole drill",
  OP20150822: "Motor grader",
  OP20180930: "Water cart",
  "793F": "Haul truck",
};

export function rolesFromFleet(assets: FleetAsset[]): Record<string, string> {
  const roles: Record<string, string> = { ...MACHINE_ROLE };
  for (const asset of assets) {
    roles[asset.id] = asset.kind;
  }
  return roles;
}

export function machineRole(asset: string | null, roles?: Record<string, string>): string {
  if (!asset) return "Not tied to a unit";
  const table = roles ?? MACHINE_ROLE;
  return table[asset] ?? "Equipment";
}
