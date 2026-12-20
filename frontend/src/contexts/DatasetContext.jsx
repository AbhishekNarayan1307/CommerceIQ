import {
  createContext,
  useContext,
  useEffect,
  useState
} from "react";

import api from "../api/client";

const DatasetContext = createContext(null);

export function DatasetProvider({ children }) {
  const [datasets, setDatasets] = useState([]);
  const [activeDatasetId, setActiveDatasetId] = useState(
    () => localStorage.getItem("activeDatasetId")
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchDatasets = async () => {
    try {
      setError("");

      const response = await api.get("/datasets");
      const datasetList = response.data;

      setDatasets(datasetList);

      setActiveDatasetId((currentId) => {
        const exists = datasetList.some(
          (dataset) => String(dataset.id) === String(currentId)
        );

        const nextId = exists
          ? currentId
          : datasetList.length > 0
            ? String(datasetList[0].id)
            : null;

        if (nextId) {
          localStorage.setItem("activeDatasetId", nextId);
        } else {
          localStorage.removeItem("activeDatasetId");
        }

        return nextId;
      });
    } catch (err) {
      console.error("Dataset fetch error:", err);
      setError("Unable to load datasets.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDatasets();
  }, []);

  useEffect(() => {
    if (activeDatasetId) {
      localStorage.setItem("activeDatasetId", activeDatasetId);
    }
  }, [activeDatasetId]);

  const selectDataset = (id) => {
    setActiveDatasetId(String(id));
  };

  const refreshDatasets = async () => {
    await fetchDatasets();
  };

  return (
    <DatasetContext.Provider
      value={{
        datasets,
        activeDatasetId,
        selectDataset,
        refreshDatasets,
        loading,
        error
      }}
    >
      {children}
    </DatasetContext.Provider>
  );
}

export function useDataset() {
  const context = useContext(DatasetContext);

  if (!context) {
    throw new Error(
      "useDataset must be used inside DatasetProvider"
    );
  }

  return context;
}