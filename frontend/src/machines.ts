/** Fleet names for the North Ridge board. Unknown ids still group by their code. */

export const MACHINE_ROLE: Record<string, string> = {
  "793F": "Haul truck",
  "SH-02": "EX3600 shovel",
  "WT-7": "Water cart",
  "GR-04": "Grader",
};

export function machineRole(asset: string | null): string {
  if (!asset) return "Not tied to a unit";
  return MACHINE_ROLE[asset] ?? "Equipment";
}
