import type { ApiClient } from "./client.ts";

/**
 * World Heritage (PRD 4.6, H1 and H2; phase 6, notice #210; services/api/app/routers/heritage.py):
 * the countries and their traditional dress, from reviewed files on the server. The same for
 * everyone signed in.
 */
export type HeritageText = { ar: string; en: string };

export type HeritageSource = { title: string; url: string };

export type HeritageDress = {
  key: string;
  name: HeritageText;
  origin: HeritageText;
  occasions: HeritageText;
  how_to_wear: HeritageText;
  sources: HeritageSource[];
};

export type HeritageCountry = { country: string; dresses: HeritageDress[] };

export type HeritageSummary = { country: string; dresses: { key: string; name: HeritageText }[] };

export type HeritageIndex = { version: string; countries: HeritageSummary[] };

export async function heritageIndex(api: ApiClient): Promise<HeritageIndex> {
  return (await api.request<HeritageIndex>("GET", "/heritage")).data;
}

export async function heritageCountry(api: ApiClient, country: string): Promise<HeritageCountry> {
  return (await api.request<HeritageCountry>("GET", `/heritage/${encodeURIComponent(country)}`)).data;
}
