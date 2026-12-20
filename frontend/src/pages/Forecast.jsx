
import { useState } from "react";
import {
  Activity,
  BrainCircuit,
  TrendingUp
} from "lucide-react";

import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";

import api from "../api/client";

import { useDataset } from "../contexts/DatasetContext";





const currency = new Intl.NumberFormat("en-IN", {
  maximumFractionDigits: 2
});

function Forecast() {
  const { activeDatasetId } = useDataset();
  const [stockCode, setStockCode] = useState("85123A");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const handleForecast = async (event) => {
    event.preventDefault();

    if (!stockCode.trim()) {
      setError("Please enter a product StockCode.");
      return;
    }
    if (!activeDatasetId) {
      setError("Please select a dataset first.");
      return;
    }
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await api.post("/ml/forecast", {
        dataset_id: activeDatasetId,
        stock_code: stockCode.trim(),
        weeks_ahead: 1
      });

      setResult(response.data);

    } catch (err) {
      console.error("Forecast error:", err);

      setError(
        err.response?.data?.detail ||
        "Unable to generate demand forecast."
      );

    } finally {
      setLoading(false);
    }
  };

  // Prepare historical and forecast values for Recharts
  const chartData = result
    ? [
        ...result.history.map((item, index) => ({
          week: item.week,
          actual_qty: item.actual_qty,
          predicted_qty:
            index === result.history.length - 1
              ? item.actual_qty
              : null
        })),
        ...result.forecast.map((item) => ({
          week: item.week,
          actual_qty: null,
          predicted_qty: item.predicted_qty
        }))
      ]
    : [];

  const latestForecast = result?.forecast?.[0];

  return (
    <div>
      {/* Header */}
      <header className="mb-10">
        <p className="text-xs uppercase tracking-[0.2em] text-platinum-muted">
          Workspace / Machine Learning
        </p>

        <h1 className="mt-3 text-3xl font-semibold">
          Demand Forecasting
        </h1>

        <p className="mt-2 text-sm text-platinum-muted">
          Predict upcoming product demand using historical sales data.
        </p>
      </header>

      {/* Forecast Input */}
      <section className="panel p-6 sm:p-8">
        <div className="flex items-center gap-3">
          <div className="rounded-lg bg-obsidian-elevated p-3">
            <BrainCircuit size={22} className="text-platinum" />
          </div>

          <div>
            <h2 className="section-title">
              Generate Forecast
            </h2>

            <p className="mt-1 text-xs text-platinum-muted">
              Random Forest · One-week-ahead prediction
            </p>
          </div>
        </div>

        <form
          onSubmit={handleForecast}
          className="mt-7 flex flex-col gap-4 sm:flex-row sm:items-end"
        >
          <div className="flex-1">
            <label
              htmlFor="stockCode"
              className="mb-2 block text-sm text-platinum-muted"
            >
              Product StockCode
            </label>

            <input
              id="stockCode"
              type="text"
              value={stockCode}
              onChange={(event) =>
                setStockCode(event.target.value)
              }
              placeholder="e.g. 85123A"
              className="w-full rounded-lg border border-obsidian-border bg-obsidian-elevated px-4 py-3 text-sm text-white outline-none transition-colors placeholder:text-platinum-muted focus:border-platinum-muted"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="rounded-lg bg-platinum px-6 py-3 text-sm font-semibold text-obsidian transition-colors hover:bg-platinum-light disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? "Generating..." : "Generate Forecast"}
          </button>
        </form>

        <p className="mt-4 text-xs text-platinum-muted">
          Dataset ID: {activeDatasetId || "No dataset selected"} · Forecast horizon: 1 week · Forecast horizon: 1 week
        </p>

        {error && (
          <div className="mt-5 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
            {error}
          </div>
        )}
      </section>

      {/* Forecast Results */}
      {result && (
        <>
          <section className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-3">

            <div className="panel p-5">
              <Activity size={21} className="text-platinum" />

              <p className="mt-4 text-sm text-platinum-muted">
                Product
              </p>

              <h2 className="mt-2 text-2xl font-semibold">
                {result.stock_code}
              </h2>
            </div>

            <div className="panel p-5">
              <TrendingUp size={21} className="text-platinum" />

              <p className="mt-4 text-sm text-platinum-muted">
                Predicted Demand
              </p>

              <h2 className="mt-2 text-2xl font-semibold">
                {currency.format(latestForecast?.predicted_qty ?? 0)}
              </h2>

              <p className="mt-1 text-xs text-platinum-muted">
                Units for next week
              </p>
            </div>

            <div className="panel p-5">
              <BrainCircuit size={21} className="text-platinum" />

              <p className="mt-4 text-sm text-platinum-muted">
                Forecast Horizon
              </p>

              <h2 className="mt-2 text-2xl font-semibold">
                {result.horizon_weeks} Week
              </h2>

              <p className="mt-1 text-xs text-platinum-muted">
                Direct one-step prediction
              </p>
            </div>

          </section>

          {/* Demand Chart */}
          <section className="panel mt-6 p-6">
            <div className="mb-6">
              <h2 className="section-title">
                Historical vs Predicted Demand
              </h2>

              <p className="mt-1 text-xs text-platinum-muted">
                Weekly product demand comparison
              </p>
            </div>

            <div className="mb-4 flex flex-wrap gap-5 text-xs text-platinum-muted">
              <span className="flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-platinum" />
                Actual demand
              </span>

              <span className="flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-status-success" />
                Predicted demand
              </span>
            </div>

            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid
                    stroke="#34363B"
                    strokeDasharray="3 3"
                    vertical={false}
                  />

                  <XAxis
                    dataKey="week"
                    stroke="#A1A1AA"
                    tick={{ fill: "#A1A1AA", fontSize: 10 }}
                  />

                  <YAxis
                    stroke="#A1A1AA"
                    tick={{ fill: "#A1A1AA", fontSize: 11 }}
                  />

                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#202124",
                      border: "1px solid #484A4E",
                      borderRadius: "8px",
                      color: "#F4F4F5"
                    }}
                  />

                  <Line
                    type="monotone"
                    dataKey="actual_qty"
                    name="Actual Demand"
                    stroke="#BFC2C7"
                    strokeWidth={2}
                    connectNulls
                    dot={{ r: 4, fill: "#E2E4E8" }}
                  />

                  <Line
                    type="monotone"
                    dataKey="predicted_qty"
                    name="Predicted Demand"
                    stroke="#34D399"
                    strokeWidth={2.5}
                    connectNulls
                    strokeDasharray="6 4"
                    dot={{ r: 5, fill: "#34D399" }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </section>

          {/* History Table */}
          <section className="panel mt-6 overflow-hidden">
            <div className="border-b border-obsidian-border p-6">
              <h2 className="section-title">
                Forecast Details
              </h2>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-obsidian-elevated text-xs uppercase text-platinum-muted">
                  <tr>
                    <th className="px-5 py-4">Week</th>
                    <th className="px-5 py-4">Demand</th>
                    <th className="px-5 py-4">Type</th>
                  </tr>
                </thead>

                <tbody>
                  {result.history.map((item) => (
                    <tr
                      key={`actual-${item.week}`}
                      className="border-t border-obsidian-border"
                    >
                      <td className="px-5 py-4">{item.week}</td>
                      <td className="px-5 py-4">
                        {currency.format(item.actual_qty)}
                      </td>
                      <td className="px-5 py-4 text-platinum-muted">
                        Actual
                      </td>
                    </tr>
                  ))}

                  {result.forecast.map((item) => (
                    <tr
                      key={`forecast-${item.week}`}
                      className="border-t border-obsidian-border"
                    >
                      <td className="px-5 py-4">{item.week}</td>
                      <td className="px-5 py-4 font-semibold text-status-success">
                        {currency.format(item.predicted_qty)}
                      </td>
                      <td className="px-5 py-4 text-status-success">
                        Predicted
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <p className="mt-4 text-xs text-platinum-muted">
            {result.note}. Predictions are estimates, not guaranteed sales.
          </p>
        </>
      )}
    </div>
  );
}

export default Forecast;
