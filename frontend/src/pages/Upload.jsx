
import { useState } from "react";
import { UploadCloud, FileSpreadsheet, CheckCircle2 } from "lucide-react";
import api from "../api/client";
import { useDataset } from "../contexts/DatasetContext";



function Upload() {
  const { selectDataset, refreshDatasets } = useDataset();
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const handleUpload = async (event) => {
    event.preventDefault();

    if (!file) {
      setError("Please select a CSV or Excel file.");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await api.post("/upload", formData);

      setResult(response.data);

      // Make the newly uploaded dataset active
      selectDataset(response.data.dataset_id);

      // Refresh the available dataset list
      await refreshDatasets();
    } catch (err) {
    console.error("Upload error:", err);

    setError(
        err.code === "ECONNABORTED"
            ? "Upload timed out. Please try again."
            : err.response?.data?.detail ||
            err.message ||
            "Dataset upload failed."
  );
} finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <header className="mb-10">
        <p className="text-xs uppercase tracking-[0.2em] text-platinum-muted">
          Workspace / Data Management
        </p>

        <h1 className="mt-3 text-3xl font-semibold">
          Dataset Upload
        </h1>

        <p className="mt-2 text-sm text-platinum-muted">
          Upload retail transaction data for analysis.
        </p>
      </header>

      <div className="panel mx-auto max-w-3xl p-6 sm:p-8">

        <form onSubmit={handleUpload}>
          <label
            htmlFor="dataset"
            className="flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-obsidian-border bg-obsidian-elevated/40 px-5 py-12 text-center transition-colors hover:border-platinum-muted"
          >
            <UploadCloud
              size={42}
              className="text-platinum"
            />

            <h2 className="mt-5 font-medium">
              Select your retail dataset
            </h2>

            <p className="mt-2 text-sm text-platinum-muted">
              Supported formats: CSV and XLSX
            </p>

            <span className="mt-5 rounded-lg border border-obsidian-border bg-obsidian-card px-4 py-2 text-sm">
              Browse files
            </span>

            <input
              id="dataset"
              type="file"
              accept=".csv,.xlsx"
              className="hidden"
              onChange={(event) => {
                setFile(event.target.files?.[0] || null);
                setError("");
                setResult(null);
              }}
            />
          </label>

          {file && (
            <div className="mt-5 flex items-center gap-3 rounded-lg border border-obsidian-border bg-obsidian-elevated p-4">
              <FileSpreadsheet className="text-platinum" />

              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium">
                  {file.name}
                </p>

                <p className="text-xs text-platinum-muted">
                  {(file.size / (1024 * 1024)).toFixed(2)} MB
                </p>
              </div>
            </div>
          )}

          {error && (
            <div className="mt-5 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={!file || loading}
            className="mt-6 w-full rounded-lg bg-platinum px-5 py-3 text-sm font-semibold text-obsidian transition-colors hover:bg-platinum-light disabled:cursor-not-allowed disabled:opacity-40"
          >
            {loading ? "Processing dataset..." : "Upload and Process"}
          </button>
        </form>
      </div>

      {result && (
        <div className="panel mx-auto mt-6 max-w-3xl p-6">
          <div className="flex items-center gap-3">
            <CheckCircle2 className="text-status-success" size={24} />

            <h2 className="font-semibold">
              Dataset processed successfully
            </h2>
          </div>

          <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="rounded-lg bg-obsidian-elevated p-4">
              <p className="text-xs text-platinum-muted">
                Dataset ID
              </p>
              <p className="mt-2 text-xl font-semibold">
                {result.dataset_id}
              </p>
            </div>

            <div className="rounded-lg bg-obsidian-elevated p-4">
              <p className="text-xs text-platinum-muted">
                Raw Rows
              </p>
              <p className="mt-2 text-xl font-semibold">
                {result.raw_rows.toLocaleString("en-IN")}
              </p>
            </div>

            <div className="rounded-lg bg-obsidian-elevated p-4">
              <p className="text-xs text-platinum-muted">
                Clean Rows
              </p>
              <p className="mt-2 text-xl font-semibold">
                {result.clean_rows.toLocaleString("en-IN")}
              </p>
            </div>

            <div className="rounded-lg bg-obsidian-elevated p-4">
              <p className="text-xs text-platinum-muted">
                Gross Revenue
              </p>
              <p className="mt-2 text-xl font-semibold">
                {new Intl.NumberFormat("en-IN", {
                  style: "currency",
                  currency: "INR",
                  maximumFractionDigits: 2
                }).format(result.gross_revenue)}
              </p>
            </div>
          </div>

          <p className="mt-5 text-xs text-platinum-muted">
            {result.filename}
          </p>
        </div>
      )}
    </div>
  );
}

export default Upload;
