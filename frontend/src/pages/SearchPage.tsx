import { useQuery } from "@tanstack/react-query";
import { Search, Users, Hash, MessageSquare, User, Lock } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { globalSearch } from "../api/search";
import { getTeams } from "../api/teams";
import { useAppStore } from "../store/appStore";
import { useLang } from "../i18n/LangContext";
import type { Channel, Team } from "../types";

const MIN_LENGTH = 2;

/** Wraps each case-insensitive match of `q` in a highlight. */
function Highlight({ text, q }: { text: string; q: string }) {
  if (!q) return <>{text}</>;
  const parts = text.split(new RegExp(`(${q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})`, "gi"));
  return (
    <>
      {parts.map((p, i) =>
        p.toLowerCase() === q.toLowerCase() ? (
          <mark key={i} className="bg-yellow-200 text-gray-900 rounded px-0.5">{p}</mark>
        ) : (
          <span key={i}>{p}</span>
        )
      )}
    </>
  );
}

function Section({ icon, title, count, children }: {
  icon: React.ReactNode; title: string; count: number; children: React.ReactNode;
}) {
  return (
    <div className="bg-white rounded-2xl border border-gray-200 overflow-hidden">
      <div className="flex items-center gap-2 px-4 py-3 border-b border-gray-100">
        {icon}
        <h2 className="text-sm font-semibold text-gray-700">{title}</h2>
        <span className="ml-auto text-xs bg-gray-100 text-gray-500 rounded-full px-2 py-0.5">{count}</span>
      </div>
      <div className="divide-y divide-gray-100">{children}</div>
    </div>
  );
}

export default function SearchPage() {
  const { tr } = useLang();
  const navigate = useNavigate();
  const { setActiveTeam, setActiveChannel } = useAppStore();
  const [input, setInput] = useState("");
  const [query, setQuery] = useState("");

  // Debounce typing by 300 ms.
  useEffect(() => {
    const t = setTimeout(() => setQuery(input.trim()), 300);
    return () => clearTimeout(t);
  }, [input]);

  const { data: teams = [] } = useQuery({
    queryKey: ["teams"],
    queryFn: () => getTeams().then((r) => r.data?.data ?? r.data),
  });

  const { data, isFetching } = useQuery({
    queryKey: ["search", query],
    queryFn: () => globalSearch(query).then((r) => r.data.results),
    enabled: query.length >= MIN_LENGTH,
  });

  const findTeam = (id: number, name: string): Team =>
    (teams as Team[]).find((t) => t.id === id) ?? ({ id, name } as Team);

  const openTeam = (id: number, name: string) => {
    setActiveTeam(findTeam(id, name));
    navigate("/");
  };

  const openChannel = (teamId: number, teamName: string, channelId: number, channelName: string) => {
    setActiveTeam(findTeam(teamId, teamName));
    setActiveChannel({ id: channelId, name: channelName, team: teamId } as Channel);
    navigate("/");
  };

  const r = data;
  const total = r ? r.people.length + r.teams.length + r.channels.length + r.messages.length : 0;

  return (
    <div className="flex-1 bg-[#F3F2F1] overflow-y-auto">
      <div className="max-w-3xl mx-auto py-8 px-6">
        <div className="flex items-center gap-2 mb-5">
          <Search size={20} className="text-[#6264A7]" />
          <h1 className="text-lg font-semibold text-gray-800">{tr("searchTitle")}</h1>
        </div>

        <div className="flex items-center gap-3 bg-white border border-gray-200 rounded-2xl px-4 py-3 focus-within:border-[#6264A7] mb-6">
          <Search size={18} className="text-gray-400" />
          <input
            autoFocus
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={tr("searchPlaceholder")}
            className="flex-1 bg-transparent text-sm text-gray-800 placeholder-gray-400 focus:outline-none"
          />
          {isFetching && <span className="text-xs text-gray-400">{tr("loading")}</span>}
        </div>

        {query.length < MIN_LENGTH ? (
          <p className="text-sm text-gray-400 text-center mt-16">{tr("typeToSearch")}</p>
        ) : r && total === 0 ? (
          <p className="text-sm text-gray-400 text-center mt-16">{tr("noResults")}</p>
        ) : r ? (
          <div className="space-y-4">
            {r.teams.length > 0 && (
              <Section icon={<Users size={16} className="text-[#6264A7]" />} title={tr("teams")} count={r.teams.length}>
                {r.teams.map((t) => (
                  <button key={t.id} onClick={() => openTeam(t.id, t.name)}
                    className="w-full text-left px-4 py-2.5 hover:bg-gray-50">
                    <p className="text-sm font-medium text-gray-800"><Highlight text={t.name} q={query} /></p>
                    {t.description && <p className="text-xs text-gray-500 truncate"><Highlight text={t.description} q={query} /></p>}
                  </button>
                ))}
              </Section>
            )}

            {r.channels.length > 0 && (
              <Section icon={<Hash size={16} className="text-[#6264A7]" />} title={tr("channels")} count={r.channels.length}>
                {r.channels.map((c) => (
                  <button key={c.id} onClick={() => openChannel(c.team_id, c.team_name, c.id, c.name)}
                    className="w-full text-left px-4 py-2.5 hover:bg-gray-50 flex items-center gap-2">
                    {c.is_private ? <Lock size={13} className="text-gray-400" /> : <Hash size={13} className="text-gray-400" />}
                    <span className="text-sm font-medium text-gray-800"><Highlight text={c.name} q={query} /></span>
                    <span className="text-xs text-gray-400">· {c.team_name}{c.is_private ? ` · ${tr("privateChannel")}` : ""}</span>
                  </button>
                ))}
              </Section>
            )}

            {r.messages.length > 0 && (
              <Section icon={<MessageSquare size={16} className="text-[#6264A7]" />} title={tr("messagesLabel")} count={r.messages.length}>
                {r.messages.map((m) => (
                  <button key={m.id} onClick={() => openChannel(m.team_id, m.team_name, m.channel_id, m.channel_name)}
                    className="w-full text-left px-4 py-2.5 hover:bg-gray-50">
                    <div className="flex items-center gap-2 text-xs text-gray-400 mb-0.5">
                      <span className="font-medium text-gray-600">{m.author}</span>
                      <span>· #{m.channel_name} · {m.team_name}</span>
                      <span className="ml-auto">{new Date(m.created_at).toLocaleDateString()}</span>
                    </div>
                    <p className="text-sm text-gray-700 line-clamp-2"><Highlight text={m.content} q={query} /></p>
                  </button>
                ))}
              </Section>
            )}

            {r.people.length > 0 && (
              <Section icon={<User size={16} className="text-[#6264A7]" />} title={tr("people")} count={r.people.length}>
                {r.people.map((p) => (
                  <div key={p.id} className="px-4 py-2.5 flex items-center gap-3">
                    <div className="w-7 h-7 rounded-full bg-[#6264A7] flex items-center justify-center text-white text-xs font-medium">
                      {p.name[0]?.toUpperCase()}
                    </div>
                    <div>
                      <p className="text-sm font-medium text-gray-800"><Highlight text={p.name} q={query} /></p>
                      <p className="text-xs text-gray-500"><Highlight text={p.email} q={query} /></p>
                    </div>
                  </div>
                ))}
              </Section>
            )}
          </div>
        ) : null}
      </div>
    </div>
  );
}
