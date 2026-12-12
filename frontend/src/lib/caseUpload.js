import { api } from "@/lib/api";

const CHUNK = 5 * 1024 * 1024;
const DIRECT_MAX = 8 * 1024 * 1024;
export const MAX_UPLOAD = 500 * 1024 * 1024;
export const mb = (bytes) => `${(bytes / 1024 / 1024).toFixed(bytes < 10485760 ? 1 : 0)} MB`;

const sendChunk = async (url, build) => {
  for (let attempt = 0; ; attempt++) {
    try {
      return await api.post(url, build(), { timeout: 120000 });
    } catch (err) {
      if (err.response || attempt === 2) throw err;
      await new Promise((resolve) => setTimeout(resolve, 1500 * (attempt + 1)));
    }
  }
};

export async function uploadCaseFile(caseId, file, batchId, onProgress = () => {}) {
  if (file.size <= DIRECT_MAX) {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("batch_id", batchId);
    return (await api.post(`/cases/${caseId}/files`, fd)).data;
  }
  const uploadId = crypto.randomUUID().replace(/-/g, "");
  const total = Math.ceil(file.size / CHUNK);
  for (let i = 0; i < total; i++) {
    await sendChunk(`/cases/${caseId}/uploads/chunk`, () => {
      const fd = new FormData();
      fd.append("upload_id", uploadId);
      fd.append("chunk_index", i);
      fd.append("total_size", file.size);
      fd.append("filename", file.name);
      fd.append("file", file.slice(i * CHUNK, (i + 1) * CHUNK), "parte");
      return fd;
    });
    onProgress((i + 1) / total);
  }
  const { data } = await api.post(
    `/cases/${caseId}/uploads/complete`,
    { upload_id: uploadId, total_chunks: total, filename: file.name, batch_id: batchId },
    { timeout: 300000 },
  );
  return data;
}
