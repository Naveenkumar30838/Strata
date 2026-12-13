import { useEffect, useRef, useState } from "react";

const defaultConfig = (mode = "Cloud") => ({
  engine: "MySQL",
  mode,
  host: mode === "Local" ? "127.0.0.1" : "",
  port: 3306,
  user: mode === "Local" ? "root" : "",
  password: "",
  database: "",
  use_ssl: mode === "Cloud",
  ca_path: "",
});

function ConnectionCard({
  title,
  accent,
  config,
  engines,
  isDesktop,
  disabled,
  onChange,
  onLog,
}) {
  const [uri, setUri] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [testing, setTesting] = useState(false);
  const [status, setStatus] = useState({ type: "", text: "Not tested" });

  const updateField = (key, value) => {
    onChange({ ...config, [key]: value });
  };

  const handleModeSwitch = (mode) => {
    if (mode === "Local") {
      onChange({
        ...config,
        mode,
        use_ssl: false,
        host: config.host || "127.0.0.1",
        user: config.user || "root",
      });
    } else {
      onChange({
        ...config,
        mode,
        use_ssl: true,
        host:
          config.host === "127.0.0.1" || config.host === "localhost"
            ? ""
            : config.host,
      });
    }
  };

  const handleParseUri = async () => {
    if (!uri.trim()) return;
    try {
      const res = await fetch("/api/parse-uri", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ engine: config.engine, uri }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Invalid URI");
      onChange(data);
      setStatus({ type: "", text: `Filled (${data.mode} mode)` });
    } catch (err) {
      setStatus({ type: "err", text: err.message });
    }
  };

  const handleBrowseCa = async () => {
    if (window.pywebview?.api?.pick_ca_cert) {
      const selectedPath = await window.pywebview.api.pick_ca_cert();
      if (selectedPath) {
        updateField("ca_path", selectedPath);
      }
    }
  };

  const handleTest = async () => {
    setTesting(true);
    setStatus({ type: "", text: "Testing connection..." });
    try {
      const res = await fetch("/api/test-connection", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...config, port: Number(config.port) || 3306 }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Connection failed");
      setStatus({ type: "ok", text: data.summary });
      onLog(`[TEST OK] ${data.summary}`);
    } catch (err) {
      setStatus({ type: "err", text: err.message });
      onLog(`[TEST FAILED] ${err.message}`);
    } finally {
      setTesting(false);
    }
  };

  return (
    <div className="card">
      <div className="card-header">
        <span className={`card-title ${accent}`}>{title}</span>
        <select
          style={{ width: "160px" }}
          value={config.engine}
          disabled={disabled}
          onChange={(e) => updateField("engine", e.target.value)}
        >
          {engines.map((eng) => (
            <option key={eng.name} value={eng.name} disabled={!eng.enabled}>
              {eng.enabled ? eng.name : `${eng.name} (Stage ${eng.stage})`}
            </option>
          ))}
        </select>
      </div>

      <div className="segmented">
        {["Cloud", "Local"].map((mode) => (
          <button
            key={mode}
            type="button"
            disabled={disabled}
            className={config.mode === mode ? "active" : ""}
            onClick={() => handleModeSwitch(mode)}
          >
            {mode}
          </button>
        ))}
      </div>

      <div className="row">
        <label>URI Paste</label>
        <input
          type="text"
          disabled={disabled}
          value={uri}
          onChange={(e) => setUri(e.target.value)}
          placeholder="mysql://user:pass@host:3306/db?ssl-mode=REQUIRED"
        />
        <button type="button" disabled={disabled} onClick={handleParseUri}>
          Fill
        </button>
      </div>

      <div className="row two-col">
        <label>Host</label>
        <input
          type="text"
          disabled={disabled}
          value={config.host}
          onChange={(e) => updateField("host", e.target.value)}
          placeholder="127.0.0.1 or mysql-xxx.aivencloud.com"
        />
      </div>

      <div className="row two-col">
        <label>Port</label>
        <input
          type="number"
          disabled={disabled}
          value={config.port}
          onChange={(e) => updateField("port", e.target.value)}
        />
      </div>

      <div className="row two-col">
        <label>Username</label>
        <input
          type="text"
          disabled={disabled}
          value={config.user}
          onChange={(e) => updateField("user", e.target.value)}
          placeholder="root or avnadmin"
        />
      </div>

      <div className="row">
        <label>Password</label>
        <input
          type={showPw ? "text" : "password"}
          disabled={disabled}
          value={config.password}
          onChange={(e) => updateField("password", e.target.value)}
          placeholder="Leave blank if none"
        />
        <button
          type="button"
          disabled={disabled}
          onClick={() => setShowPw((prev) => !prev)}
        >
          {showPw ? "Hide" : "Show"}
        </button>
      </div>

      <div className="row two-col">
        <label>Database</label>
        <input
          type="text"
          disabled={disabled}
          value={config.database}
          onChange={(e) => updateField("database", e.target.value)}
          placeholder="hostel_db or defaultdb"
        />
      </div>

      <label className="checkbox-row">
        <input
          type="checkbox"
          disabled={disabled}
          checked={config.use_ssl}
          onChange={(e) => updateField("use_ssl", e.target.checked)}
        />
        Use SSL/TLS (required for Aiven, Railway, Render)
      </label>

      <div className={isDesktop ? "row" : "row two-col"}>
        <label>CA Cert</label>
        <input
          type="text"
          disabled={disabled || !config.use_ssl}
          value={config.ca_path}
          onChange={(e) => updateField("ca_path", e.target.value)}
          placeholder="Optional path to ca.pem"
        />
        {isDesktop && (
          <button
            type="button"
            disabled={disabled || !config.use_ssl}
            onClick={handleBrowseCa}
          >
            Browse
          </button>
        )}
      </div>

      <div className="panel-footer">
        <button
          type="button"
          disabled={disabled || testing}
          onClick={handleTest}
        >
          {testing ? "Testing..." : "Test Connection"}
        </button>
        <span className={`status-text ${status.type}`} title={status.text}>
          {status.text}
        </span>
      </div>
    </div>
  );
}

export default function App() {
  const [engines, setEngines] = useState([
    { name: "MySQL", enabled: true, stage: 1 },
  ]);
  const [isDesktop, setIsDesktop] = useState(() => Boolean(window.pywebview));
  const [source, setSource] = useState(() => defaultConfig("Cloud"));
  const [destination, setDestination] = useState(() => defaultConfig("Cloud"));
  const [options, setOptions] = useState({
    drop_existing: true,
    copy_views: true,
    copy_triggers: true,
    batch_size: 1000,
  });

  const [running, setRunning] = useState(false);
  const [jobId, setJobId] = useState(null);
  const [progress, setProgress] = useState({ value: 0, label: "Ready" });
  const [logs, setLogs] = useState([]);

  const eventSourceRef = useRef(null);
  const logBoxRef = useRef(null);

  useEffect(() => {
    const onWebviewReady = () => setIsDesktop(true);
    window.addEventListener("pywebviewready", onWebviewReady);

    fetch("/api/engines")
      .then((res) => res.json())
      .then((data) => {
        if (data.engines?.length) setEngines(data.engines);
      })
      .catch(() => {});

    return () => {
      window.removeEventListener("pywebviewready", onWebviewReady);
      if (eventSourceRef.current) eventSourceRef.current.close();
    };
  }, []);

  useEffect(() => {
    if (logBoxRef.current) {
      logBoxRef.current.scrollTop = logBoxRef.current.scrollHeight;
    }
  }, [logs]);

  const appendLog = (message, timestamp) => {
    const time = timestamp || new Date().toTimeString().slice(0, 8);
    setLogs((prev) => [...prev, `[${time}] ${message}`]);
  };

  const handleSwap = () => {
    if (running) return;
    setSource(destination);
    setDestination(source);
  };

  const handleStart = async () => {
    if (!source.host || !source.user || !source.database) {
      alert("Fill in Source Host, Username, and Database.");
      return;
    }
    if (!destination.host || !destination.user || !destination.database) {
      alert("Fill in Destination Host, Username, and Database.");
      return;
    }

    const warning =
      `Source: ${source.host}:${source.port}/${source.database}\n` +
      `Destination: ${destination.host}:${destination.port}/${destination.database}\n\n` +
      (options.drop_existing
        ? "Existing tables and views on DESTINATION will be DROPPED and replaced.\n\n"
        : "") +
      "Proceed with migration?";

    if (!window.confirm(warning)) return;

    setRunning(true);
    setProgress({ value: 0, label: "Starting migration..." });
    appendLog("--------------------------------------------------");

    try {
      const res = await fetch("/api/migrations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          source: { ...source, port: Number(source.port) || 3306 },
          destination: { ...destination, port: Number(destination.port) || 3306 },
          options: { ...options, batch_size: Number(options.batch_size) },
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Could not start migration");

      setJobId(data.job_id);
      const es = new EventSource(`/api/migrations/${data.job_id}/events`);
      eventSourceRef.current = es;

      es.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        if (msg.type === "log") {
          appendLog(msg.message, msg.timestamp);
        } else if (msg.type === "progress") {
          setProgress({ value: msg.value, label: msg.label });
        } else if (msg.type === "finished") {
          es.close();
          eventSourceRef.current = null;
          setRunning(false);
          setJobId(null);

          if (msg.status === "completed") {
            setProgress({ value: 1, label: "Migration completed" });
          } else if (msg.status === "cancelled") {
            setProgress((prev) => ({ ...prev, label: "Cancelled" }));
          } else {
            setProgress((prev) => ({ ...prev, label: "Failed — check logs" }));
          }
        }
      };

      es.onerror = () => {
        es.close();
        eventSourceRef.current = null;
        setRunning(false);
        appendLog("Lost connection to backend event stream.");
      };
    } catch (err) {
      setRunning(false);
      appendLog(`ERROR: ${err.message}`);
    }
  };

  const handleCancel = async () => {
    if (!jobId) return;
    await fetch(`/api/migrations/${jobId}/cancel`, { method: "POST" });
  };

  return (
    <div className="page">
      <header className="topbar">
        <div className="brand">
          <h1>Strata</h1>
          <p>Open-source database migration studio — Local, Cloud, and multi-engine ready</p>
        </div>
        <div className="topbar-actions">
          <span className="badge">Stage 1: MySQL</span>
          <button type="button" disabled={running} onClick={handleSwap}>
            Swap Source ↔ Dest
          </button>
        </div>
      </header>

      <section className="grid-two">
        <ConnectionCard
          title="Source Database (Read From)"
          accent="source"
          config={source}
          engines={engines}
          isDesktop={isDesktop}
          disabled={running}
          onChange={setSource}
          onLog={appendLog}
        />
        <ConnectionCard
          title="Destination Database (Write To)"
          accent="dest"
          config={destination}
          engines={engines}
          isDesktop={isDesktop}
          disabled={running}
          onChange={setDestination}
          onLog={appendLog}
        />
      </section>

      <section className="card">
        <div className="controls-options">
          <label>
            <input
              type="checkbox"
              disabled={running}
              checked={options.drop_existing}
              onChange={(e) =>
                setOptions({ ...options, drop_existing: e.target.checked })
              }
            />
            Overwrite destination (drop existing tables & views)
          </label>

          <label>
            <input
              type="checkbox"
              disabled={running}
              checked={options.copy_views}
              onChange={(e) =>
                setOptions({ ...options, copy_views: e.target.checked })
              }
            />
            Copy Views
          </label>

          <label>
            <input
              type="checkbox"
              disabled={running}
              checked={options.copy_triggers}
              onChange={(e) =>
                setOptions({ ...options, copy_triggers: e.target.checked })
              }
            />
            Copy Triggers
          </label>

          <label>
            Batch Size:
            <select
              style={{ width: "90px" }}
              disabled={running}
              value={options.batch_size}
              onChange={(e) =>
                setOptions({ ...options, batch_size: Number(e.target.value) })
              }
            >
              {[250, 500, 1000, 2500, 5000].map((size) => (
                <option key={size} value={size}>
                  {size}
                </option>
              ))}
            </select>
          </label>
        </div>

        <div className="controls-actions">
          <div className="progress-wrap">
            <div className="progress-label">
              {Math.round(progress.value * 100)}% — {progress.label}
            </div>
            <div className="progress-track">
              <div
                className="progress-fill"
                style={{ width: `${Math.round(progress.value * 100)}%` }}
              />
            </div>
          </div>

          <button
            type="button"
            className="primary"
            disabled={running}
            onClick={handleStart}
          >
            Move Database
          </button>

          <button
            type="button"
            className="danger"
            disabled={!running}
            onClick={handleCancel}
          >
            Cancel
          </button>
        </div>
      </section>

      <section className="card">
        <div className="log-header">
          <strong>Migration Log</strong>
          <button type="button" onClick={() => setLogs([])}>
            Clear
          </button>
        </div>
        <div className="log-box" ref={logBoxRef}>
          {logs.length === 0 ? "Ready. Test both connections to begin." : logs.join("\n")}
        </div>
      </section>
    </div>
  );
}