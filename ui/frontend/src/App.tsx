import Chat from "./components/Chat";

export default function App() {
  return (
    <div className="app">
      <header>
        <h1>Sovereign Enterprise RAG</h1>
        <p>Air-gapped technical document Q&amp;A</p>
      </header>
      <Chat />
    </div>
  );
}
