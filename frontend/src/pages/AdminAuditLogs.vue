<script setup>
import { computed, onMounted, ref } from "vue";

const apiBase = "http://127.0.0.1:5000";

const loading = ref(false);
const errorMessage = ref("");
const rows = ref([]);

const actionFilter = ref("");
const entityFilter = ref("");
const limit = ref(200);

const distinctActions = computed(() => {
  return [...new Set(rows.value.map((r) => r.action).filter(Boolean))].sort();
});

const distinctEntities = computed(() => {
  return [...new Set(rows.value.map((r) => r.entity).filter(Boolean))].sort();
});

async function fetchAuditLogs() {
  loading.value = true;
  errorMessage.value = "";

  const params = new URLSearchParams();
  params.set("limit", String(limit.value || 200));
  if (actionFilter.value) params.set("action", actionFilter.value);
  if (entityFilter.value) params.set("entity", entityFilter.value);

  try {
    const res = await fetch(
      `${apiBase}/api/admin/audit-logs?${params.toString()}`,
    );
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to fetch audit logs";
      return;
    }
    rows.value = Array.isArray(data) ? data : [];
  } catch {
    errorMessage.value = "An error occurred while fetching audit logs";
  } finally {
    loading.value = false;
  }
}

function toLocal(dt) {
  if (!dt) return "-";
  const d = new Date(dt);
  if (Number.isNaN(d.getTime())) return dt;
  return d.toLocaleString();
}

onMounted(async () => {
  await fetchAuditLogs();
});
</script>

<template>
  <section>
    <h1>Admin Audit Logs</h1>
    <p>
      Track who changed what and when across admin, appointments, and
      treatments.
    </p>

    <p v-if="loading">Loading logs...</p>
    <p v-if="errorMessage">{{ errorMessage }}</p>

    <label>Action:</label>
    <input
      v-model="actionFilter"
      list="action-options"
      placeholder="e.g. update_user"
    />
    <datalist id="action-options">
      <option v-for="a in distinctActions" :key="a" :value="a" />
    </datalist>

    <label>Entity:</label>
    <input
      v-model="entityFilter"
      list="entity-options"
      placeholder="e.g. Appointment"
    />
    <datalist id="entity-options">
      <option v-for="e in distinctEntities" :key="e" :value="e" />
    </datalist>

    <label>Limit:</label>
    <input v-model.number="limit" type="number" min="1" max="1000" />

    <button class="btn btn-secondary btn-sm" @click="fetchAuditLogs" :disabled="loading">Apply Filters</button>

    <table v-if="!loading && rows.length">
      <thead>
        <tr>
          <th>Time</th>
          <th>User</th>
          <th>Action</th>
          <th>Entity</th>
          <th>Details</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="row.id">
          <td>{{ toLocal(row.created_at) }}</td>
          <td>{{ row.username || `User #${row.user_id}` }}</td>
          <td>{{ row.action }}</td>
          <td>{{ row.entity }}</td>
          <td>{{ row.details || "-" }}</td>
        </tr>
      </tbody>
    </table>

    <p v-else-if="!loading">No audit log entries found.</p>
  </section>
</template>

<style scoped></style>
