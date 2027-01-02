// DevPanel — a LOCAL-ONLY playtest cheat sheet (unlock units, grant currency,
// reset the save). App mounts it only under `import.meta.env.DEV`, and every
// action lives behind the same gate in GameStateContext (`dev` is undefined in
// production). So in the deployed Netlify build this whole module tree-shakes
// away and nothing here can touch the live game.
import { useState, type CSSProperties } from "react";
import { getUnitDef } from "@/data/units";
import { PROMOTIONS, STEPS } from "@/data/promotions";
import { RARITIES } from "@/data/rarities";
import { trialQualities, trialRift, tryQuality, tryRift } from "@/state/trial";
import { readAtlasSeen, writeAtlasSeen } from "@/components/atlas/atlasSeen";
import { useGameState } from "@/state/GameStateContext";

const wrap: CSSProperties = {
  position: "fixed",
  left: 10,
  bottom: 10,
  zIndex: 99999,
  fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace",
  fontSize: 12,
};

const panel: CSSProperties = {
  marginBottom: 8,
  padding: "10px 12px",
  width: 190,
  background: "rgba(17, 17, 24, 0.94)",
  border: "1px solid #6d28d9",
  borderRadius: 8,
  boxShadow: "0 6px 20px rgba(0,0,0,0.5)",
  color: "#e5e7eb",
  display: "flex",
  flexDirection: "column",
  gap: 6,
};

const btn: CSSProperties = {
  padding: "6px 8px",
  background: "#312e81",
  border: "1px solid #6d28d9",
  borderRadius: 5,
  color: "#ede9fe",
  cursor: "pointer",
  textAlign: "left",
};

const fab: CSSProperties = {
  padding: "6px 10px",
  background: "#6d28d9",
  border: "1px solid #a78bfa",
  borderRadius: 6,
  color: "#fff",
  cursor: "pointer",
  boxShadow: "0 3px 10px rgba(0,0,0,0.5)",
};

export function DevPanel() {
  const { save, dev } = useGameState();
  const [open, setOpen] = useState(false);
  const [who, setWho] = useState(() => Object.keys(trialQualities)[0] ?? "knight");

  // Belt-and-braces: even if this ever rendered in a prod build, the cheats
  // wouldn't exist. (It won't — App gates the mount on import.meta.env.DEV.)
  if (!dev) return null;

  return (
    <div style={wrap}>
      {open && (
        <div style={panel}>
          <div style={{ fontWeight: 700, color: "#c4b5fd", letterSpacing: 0.5 }}>
            DEV — local only
          </div>
          <div style={{ opacity: 0.8 }}>
            {save.gold}g · {save.soulShards} shards · {save.starmetal} starmetal · {save.unlockedUnits.length} units
            · {Object.keys(save.items).length} items
          </div>
          <button style={btn} onClick={dev.unlockAllUnits}>
            Unlock all units
          </button>
          <button style={btn} onClick={() => dev.addGold(5000)}>
            +5000 gold
          </button>
          <button style={btn} onClick={() => dev.addShards(100)}>
            +100 shards
          </button>
          <button style={btn} onClick={() => dev.addStarmetal(1)}>
            +1 Starmetal
          </button>
          <button style={btn} onClick={dev.unlockAllDungeons}>
            Unlock all dungeons
          </button>
          <button style={btn} onClick={dev.unlockAllModes}>
            Unlock all dungeon modes
          </button>
          <button style={btn} onClick={dev.revealBestiary}>
            Reveal full bestiary
          </button>
          <button style={btn} onClick={dev.grantAllItems}>
            Grant all items
          </button>
          {/* Try a unit at a quality it has not earned (the page starts afresh), or give it what
              earning it takes. */}
          <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }} role="group" aria-label={`${getUnitDef(who).name}'s quality`}>
            <select value={who} onChange={(e) => setWho(e.target.value)} style={{ ...btn, flexBasis: "100%" }} aria-label="Whose quality">
              {Object.keys(PROMOTIONS).map((id) => <option key={id} value={id}>{getUnitDef(id).name}{trialQualities[id] ? ` (${RARITIES[trialQualities[id]!].label})` : ""}</option>)}
            </select>
            {[null, ...STEPS.filter((q) => PROMOTIONS[who][q])].map((q) => {
              const on = (trialQualities[who] ?? null) === q;
              return (
                <button
                  key={q ?? "born"} aria-pressed={on} onClick={() => tryQuality(who, q)}
                  style={{ ...btn, flex: "1 1 auto", padding: "6px 4px", fontSize: 11, textAlign: "center", ...(on ? { background: "#6d28d9", fontWeight: 700 } : {}) }}
                >
                  {q ? RARITIES[q].label : "As earned"}
                </button>
              );
            })}
            <button style={{ ...btn, flex: "1 1 auto", padding: "6px 4px", fontSize: 11 }} onClick={() => dev.addDeeds(who, 0.34)}>+1/3 of its milestones</button>
            <button style={{ ...btn, flex: "1 1 auto", padding: "6px 4px", fontSize: 11 }} onClick={dev.addHeart}>+1 Demon Heart ({save.hearts.held})</button>
          </div>
          {/* The mountain opens again each time this is pressed, whatever has been won. */}
          <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }} role="group" aria-label="The Burning Rift">
            <span style={{ flexBasis: "100%", opacity: 0.8 }}>The Burning Rift:</span>
            {([false, true] as const).map((open) => (
              <button
                key={String(open)} aria-pressed={trialRift === open}
                onClick={() => {
                  const { rift: _, ...seen } = readAtlasSeen() ?? {};
                  if (Object.keys(seen).length) writeAtlasSeen(seen);
                  tryRift(open);
                }}
                style={{ ...btn, flex: "1 1 auto", padding: "6px 4px", fontSize: 11, textAlign: "center", ...(trialRift === open ? { background: "#6d28d9", fontWeight: 700 } : {}) }}
              >
                {open ? "Let it open" : "As earned"}
              </button>
            ))}
          </div>
          <button style={btn} onClick={dev.resetGuides}>
            Reset guides (and gifts)
          </button>
          <button
            style={{ ...btn, borderColor: "#b91c1c", background: "#451a1a" }}
            onClick={() => {
              if (
                window.confirm("Reset the save to a brand-new account? This wipes local progress.")
              ) {
                dev.resetSave();
              }
            }}
          >
            Reset save
          </button>
        </div>
      )}
      <button style={fab} onClick={() => setOpen((o) => !o)}>
        {open ? (
          "✕ dev"
        ) : (
          <>
            dev
          </>
        )}
      </button>
    </div>
  );
}
