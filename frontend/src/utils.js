export function formatDate(iso) {
  return iso ? new Date(iso).toLocaleString("es-VE", { dateStyle: "medium", timeStyle: "short" }) : "";
}
