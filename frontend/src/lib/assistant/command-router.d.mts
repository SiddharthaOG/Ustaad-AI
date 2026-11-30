export type WorkshopIntent = "help" | "back" | "signup" | "context" | "workflow" | "billing" | "diagnose" | "unknown";
export function resolveWorkshopIntent(input: string): WorkshopIntent;
export function listWorkshopCapabilities(): string[];
