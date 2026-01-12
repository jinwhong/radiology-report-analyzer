import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import './App.css';
import Dashboard from './components/Dashboard';
import ReportViewer from './components/ReportViewer';
import UploadPDF from './components/UploadPDF';
import TranslationViewer from './components/TranslationViewer';
import NERViewer from './components/NERViewer';
import EntityDashboard from './components/EntityDashboard';
import EntityDetail from './components/EntityDetail';
import DoctorPortal from './pages/DoctorPortal/DoctorPortal';
import PatientPortal from './pages/PatientPortal/PatientPortal';
import PatientReport from './pages/PatientReport/PatientReport';
import PatientReportDemo from './pages/PatientReport/PatientReportDemo';

function App() {
  return (
    <Router>
      <div className="App">
        <header className="App-header">
          <h1>Radiology Report Analyzer</h1>
        </header>
        <main>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/upload" element={<UploadPDF />} />
            <Route path="/doctor" element={<DoctorPortal />} />
            <Route path="/patient" element={<PatientPortal />} />
            <Route path="/patient/:reportId" element={<PatientReport />} />
            <Route path="/demo" element={<PatientReportDemo />} />
            <Route path="/report/:reportId" element={<ReportViewer />} />
            <Route path="/translation/:reportId" element={<TranslationViewer />} />
            <Route path="/ner/:reportId" element={<NERViewer />} />
            <Route path="/entities" element={<EntityDashboard />} />
            <Route path="/entities/:entityId" element={<EntityDetail />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
