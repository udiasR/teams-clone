import api from "./client";

export interface SearchResults {
  people: { id: number; name: string; email: string }[];
  teams: { id: number; name: string; description: string }[];
  channels: { id: number; name: string; is_private: boolean; team_id: number; team_name: string }[];
  messages: {
    id: number;
    content: string;
    author: string;
    created_at: string;
    channel_id: number;
    channel_name: string;
    team_id: number;
    team_name: string;
  }[];
}

export const globalSearch = (q: string) =>
  api.get<{ query: string; results: SearchResults }>(
    `/search/?q=${encodeURIComponent(q)}`
  );
