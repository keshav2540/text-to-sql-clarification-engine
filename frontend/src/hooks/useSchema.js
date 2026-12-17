import { useCallback, useEffect, useState } from "react";
import { fetchSchema } from "../services/api";

export function useSchema() {
  const [tables, setTables] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const data = await fetchSchema();
      setTables(Array.isArray(data?.tables) ? data.tables : []);
    } catch (err) {
      setError(err?.message || "Could not load database schema.");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return { tables, isLoading, error, reloadSchema: load };
}
