import React, { useEffect, useState } from "react";
import api from "./services/api";

import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  ArcElement,
  Tooltip,
  Legend,
} from "chart.js";

import { Bar, Pie } from "react-chartjs-2";

ChartJS.register(CategoryScale, LinearScale, BarElement, ArcElement, Tooltip, Legend);

export default function App() {
  const [equipments, setEquipments] = useState([]);
  const [meta, setMeta] = useState({ dataset_id: null, filename: "", uploaded_at: "" });
  const [summary, setSummary] = useState(null);

  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [file, setFile] = useState(null);

  const fetchEquipments = async () => {
    const res = await api.get("/api/equipments/");
    setMeta({
      dataset_id: res.data.dataset_id,
      filename: res.data.filename,
      uploaded_at: res.data.uploaded_at,
    });
    setEquipments(res.data.equipments || []);
  };

  const fetchSummary = async () => {
    const res = await api.get("/api/summary/");
    setSummary(res.data);
  };

  const refreshAll = async () => {
    setLoading(true);
    setError("");
    setMessage("");
    try {
      await Promise.all([fetchEquipments(), fetchSummary()]);
    } catch (e) {
      console.error(e);
      setError(e?.response?.data?.detail || e.message || "Failed to load data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleUpload = async () => {
    setError("");
    setMessage("");

    if (!file) {
      setError("Pick a CSV file first.");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    setUploading(true);
    try {
      const res = await api.post("/api/upload/", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setMessage(`Upload successful. dataset_id=${res.data.dataset_id}`);
      setFile(null);
      await refreshAll();
    } catch (e) {
      console.error(e);
      setError(e?.response?.data?.detail || e.message || "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const downloadReport = async () => {
    try {
      setError("");
      setMessage("");

      const res = await api.get("/api/report/", { responseType: "blob" });

      const blob = new Blob([res.data], { type: "application/pdf" });
      const url = window.URL.createObjectURL(blob);

      const a = document.createElement("a");
      a.href = url;
      a.download = `equipment_report_dataset_${meta.dataset_id || "latest"}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();

      window.URL.revokeObjectURL(url);
    } catch (e) {
      console.error(e);
      setError("Failed to download PDF report");
    }
  };

  // Chart data
  const avgFlow = summary?.averages?.flowrate ?? 0;
  const avgPressure = summary?.averages?.pressure ?? 0;
  const avgTemp = summary?.averages?.temperature ?? 0;

  const averagesBarData = {
    labels: ["Flowrate", "Pressure", "Temperature"],
    datasets: [{ label: "Average", data: [avgFlow, avgPressure, avgTemp] }],
  };

  const typeDist = summary?.type_distribution ?? [];
  const typePieData = {
    labels: typeDist.map((x) => x.type),
    datasets: [{ label: "Count", data: typeDist.map((x) => x.count) }],
  };

  return (
    <div style={{ padding: 24, fontFamily: "system-ui, Arial" }}>
      <h1 style={{ marginBottom: 8 }}>Chemical Equipment Visualizer</h1>

      <div style={{ marginBottom: 16, color: "#444" }}>
        {meta.dataset_id ? (
          <div>
            <div><b>Dataset:</b> {meta.dataset_id}</div>
            <div><b>File:</b> {meta.filename}</div>
            <div><b>Uploaded:</b> {meta.uploaded_at}</div>
          </div>
        ) : (
          <div>No dataset loaded yet.</div>
        )}
      </div>

      <div style={{ display: "flex", gap: 12, alignItems: "center", marginBottom: 16 }}>
        <input type="file" accept=".csv" onChange={(e) => setFile(e.target.files?.[0] || null)} />
        <button onClick={handleUpload} disabled={uploading}>
          {uploading ? "Uploading..." : "Upload CSV"}
        </button>
        <button onClick={refreshAll} disabled={loading}>
          {loading ? "Refreshing..." : "Refresh"}
        </button>
        <button onClick={downloadReport}>
          Download PDF
        </button>
      </div>

      {error && <div style={{ color: "crimson", marginBottom: 12 }}>{error}</div>}
      {message && <div style={{ color: "green", marginBottom: 12 }}>{message}</div>}

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24, marginBottom: 24 }}>
        <div>
          <h2 style={{ marginTop: 0 }}>Averages</h2>
          <Bar data={averagesBarData} />
        </div>
        <div>
          <h2 style={{ marginTop: 0 }}>Type Distribution</h2>
          <Pie data={typePieData} />
        </div>
      </div>

      <h2>Equipment Table</h2>
      <table border="1" cellPadding="8" style={{ borderCollapse: "collapse", width: "100%", maxWidth: 900 }}>
        <thead>
          <tr>
            <th>ID</th><th>Name</th><th>Type</th><th>Flowrate</th><th>Pressure</th><th>Temperature</th>
          </tr>
        </thead>
        <tbody>
          {equipments.map((e) => (
            <tr key={e.id}>
              <td>{e.id}</td>
              <td>{e.name}</td>
              <td>{e.type}</td>
              <td>{e.flowrate}</td>
              <td>{e.pressure}</td>
              <td>{e.temperature}</td>
            </tr>
          ))}
          {!loading && equipments.length === 0 && (
            <tr><td colSpan="6" style={{ textAlign: "center" }}>No equipments found.</td></tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
