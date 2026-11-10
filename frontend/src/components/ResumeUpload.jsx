import React, { useState } from "react";

const ResumeUpload = () => {
  const [file, setFile] = useState(null);
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [status, setStatus] = useState("idle"); // idle | uploading | success | error

  const handleFileChange = (e) => {
    setError("");
    setSuccessMessage("");
    const selectedFile = e.target.files[0];
    if (!selectedFile) return;

    if (selectedFile.type !== "application/pdf") {
      setError("Please select a valid PDF file.");
      setFile(null);
      return;
    }

    setFile(selectedFile);
    setStatus("idle");
  };

  const handleUpload = async () => {
    if (!file) {
      setError("Please select a resume first.");
      return;
    }

    setStatus("uploading");
    setError("");

    const formData = new FormData();
    formData.append("resume", file); // must match the backend's expected field name

    try {
      const response = await fetch("http://localhost:8000/api/resumes", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        throw new Error("Upload failed.");
      }

      const data = await response.json();
      setStatus("success");
      setSuccessMessage("Resume uploaded successfully.");
    } catch (err) {
      setStatus("error");
      setError("Something went wrong with the file upload.");
    }
  };

  return (
    <div>
      <input type="file" accept="application/pdf" onChange={handleFileChange} />
      {file && <p>{file.name}</p>}
      {error && <p className="text-red-700">{error}</p>}
      {successMessage && <p className="text-green-700">{successMessage}</p>}
      <button onClick={handleUpload} disabled={status === "uploading"}>
        {status === "uploading" ? "Uploading..." : "Upload Resume"}
      </button>
    </div>
  );
};

export default ResumeUpload;
