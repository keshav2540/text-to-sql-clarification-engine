import { useState } from "react";
import styles from "./App.module.css";
import { ChatWindow } from "./components/ChatWindow/ChatWindow";
import { Header } from "./components/Header/Header";
import { QueryHistory } from "./components/QueryHistory/QueryHistory";
import { SchemaPanel } from "./components/SchemaPanel/SchemaPanel";
import { Sidebar } from "./components/Sidebar/Sidebar";
import { useChat } from "./hooks/useChat";
import { useSchema } from "./hooks/useSchema";
import { useSession } from "./hooks/useSession";

export function App() {
  const { sessionId, resetSession } = useSession();
  const {
    entries,
    activeEntry,
    activeId,
    pendingQuestion,
    promptText,
    setPromptText,
    isLoading,
    error,
    sendMessage,
    selectEntry,
    clearMessages,
    dismissError,
  } = useChat(sessionId);
  const { tables, isLoading: schemaLoading, error: schemaError } = useSchema();
  const [activeTab, setActiveTab] = useState("home");
  const [isSchemaOpen, setIsSchemaOpen] = useState(() =>
    typeof window !== "undefined" ? window.innerWidth > 960 : true
  );

  const handleNewChat = async () => {
    await resetSession();
    clearMessages();
    setActiveTab("home");
  };

  const handleSelectHistory = (entryId) => {
    selectEntry(entryId);
    setActiveTab("home");
  };

  const isConnected = !schemaLoading && !schemaError && tables.length > 0;

  return (
    <div className={styles.shell}>
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        onNewChat={handleNewChat}
        historyCount={entries.length}
      />

      <div className={styles.mainArea}>
        <Header
          isConnected={isConnected}
          isSchemaOpen={isSchemaOpen}
          onToggleSchema={() => setIsSchemaOpen((prev) => !prev)}
        />

        <div className={styles.contentGrid}>
          <main className={styles.centerColumn}>
            {activeTab === "home" && (
              <ChatWindow
                entries={entries}
                activeId={activeId}
                pendingQuestion={pendingQuestion}
                promptText={promptText}
                onPromptChange={setPromptText}
                isLoading={isLoading}
                error={error}
                onSendMessage={sendMessage}
                onDismissError={dismissError}
              />
            )}

            {activeTab === "history" && (
              <QueryHistory
                entries={entries}
                activeId={activeEntry?.id}
                onSelect={handleSelectHistory}
              />
            )}

            {activeTab === "database" && (
              <section className={styles.dbOverview}>
                <h2 className={styles.dbTitle}>Connected Database Tables</h2>
                <div className={styles.dbGrid}>
                  {tables.map((tbl) => (
                    <div key={tbl.name} className={styles.dbCard}>
                      <div className={styles.dbCardHead}>
                        <span className={styles.dbTableName}>{tbl.name}</span>
                        <span className={styles.dbCount}>
                          {tbl.row_count.toLocaleString("en-IN")} rows
                        </span>
                      </div>
                      <p className={styles.dbCols}>
                        {tbl.columns.map((c) => c.name).join(", ")}
                      </p>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </main>

          <SchemaPanel
            tables={tables}
            isLoading={schemaLoading}
            error={schemaError}
            isOpen={isSchemaOpen}
            onClose={() => setIsSchemaOpen(false)}
          />
        </div>
      </div>
    </div>
  );
}

export default App;
