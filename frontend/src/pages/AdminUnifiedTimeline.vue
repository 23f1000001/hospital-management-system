<script setup>
import { computed, onMounted, ref } from "vue";

const apiBase = "http://127.0.0.1:5000";

const loading = ref(false);
const errorMessage = ref("");
const successMessage = ref("");

const doctors = ref([]);
const users = ref([]);
const patients = ref([]);
const appointments = ref([]);
const treatmentByAppointment = ref({});

const statusFilter = ref("all");
const doctorFilter = ref("all");
const patientFilter = ref("all");

const showPrescriptionModal = ref(false);
const selectedAppointmentId = ref(null);
const prescriptionForm = ref({ prescriptions: "", notes: "" });

async function fetchDoctors() {
  const res = await fetch(`${apiBase}/api/admin/doctorinfo`);
  const data = await res.json();
  if (!res.ok)
    throw new Error(data.error || data.msg || "Failed to fetch doctors");
  doctors.value = Array.isArray(data) ? data : [];
}

async function fetchUsersAndPatients() {
  const usersRes = await fetch(`${apiBase}/api/admin/userinfo`);
  const usersData = await usersRes.json();
  if (!usersRes.ok)
    throw new Error(
      usersData.error || usersData.msg || "Failed to fetch users",
    );

  users.value = Array.isArray(usersData) ? usersData : [];

  const patientRows = await Promise.all(
    users.value.map(async (u) => {
      try {
        const res = await fetch(`${apiBase}/api/patient/by-user/${u.user_id}`);
        if (!res.ok) return null;
        const data = await res.json();
        return {
          patient_id: data.patient_id,
          user_id: u.user_id,
          username: u.username,
          email: u.email,
        };
      } catch {
        return null;
      }
    }),
  );

  patients.value = patientRows.filter(Boolean);
}

async function fetchAllAppointments() {
  const all = await Promise.all(
    doctors.value.map(async (doc) => {
      try {
        const res = await fetch(
          `${apiBase}/api/appointment/list/doctor/${doc.doctor_id}`,
        );
        if (!res.ok) return [];
        const data = await res.json();
        return Array.isArray(data) ? data : [];
      } catch {
        return [];
      }
    }),
  );

  const merged = all.flat();
  const uniqueById = new Map(merged.map((a) => [a.id, a]));
  appointments.value = Array.from(uniqueById.values());
}

async function enrichTreatments() {
  const entries = await Promise.all(
    appointments.value.map(async (appt) => {
      try {
        const res = await fetch(
          `${apiBase}/api/treatment/view_treatment/${appt.id}`,
        );
        if (!res.ok) return [appt.id, null];
        return [appt.id, await res.json()];
      } catch {
        return [appt.id, null];
      }
    }),
  );
  treatmentByAppointment.value = Object.fromEntries(entries);
}

function doctorName(doctorId) {
  const doc = doctors.value.find(
    (d) => Number(d.doctor_id) === Number(doctorId),
  );
  if (!doc) return `Doctor #${doctorId}`;
  return `${doc.name || "Unknown"}${doc.specialization ? ` (${doc.specialization})` : ""}`;
}

function patientName(patientId) {
  const p = patients.value.find(
    (x) => Number(x.patient_id) === Number(patientId),
  );
  if (!p) return `Patient #${patientId}`;
  return `${p.username} (#${p.patient_id})`;
}

function hasTreatment(appointmentId) {
  return !!treatmentByAppointment.value[appointmentId];
}

function treatmentFor(appointmentId) {
  return treatmentByAppointment.value[appointmentId] || null;
}

function statusBadgeClass(status) {
  if (status === "completed") return "text-bg-success";
  if (status === "cancelled") return "text-bg-danger";
  return "text-bg-secondary";
}

function rowClass(status) {
  if (status === "completed") return "table-success";
  if (status === "cancelled") return "table-danger";
  return "table-secondary";
}

function canSetCompleted(appt) {
  return ["booked", "scheduled"].includes(appt.status);
}

function canSetCancelled(appt) {
  return ["booked", "scheduled"].includes(appt.status);
}

function canEditPrescription(appt) {
  return appt.status === "completed";
}

const filteredAppointments = computed(() => {
  return [...appointments.value]
    .filter((appt) =>
      statusFilter.value === "all" ? true : appt.status === statusFilter.value,
    )
    .filter((appt) =>
      doctorFilter.value === "all"
        ? true
        : String(appt.doctor_id) === doctorFilter.value,
    )
    .filter((appt) =>
      patientFilter.value === "all"
        ? true
        : String(appt.patient_id) === patientFilter.value,
    )
    .sort((a, b) =>
      `${b.date} ${b.time_slot}`.localeCompare(`${a.date} ${a.time_slot}`),
    );
});

async function updateAppointmentStatus(appt, status) {
  loading.value = true;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    const res = await fetch(
      `${apiBase}/api/appointment/${appt.id}/update_status`,
      {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status }),
      },
    );
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to update appointment status";
      return;
    }

    successMessage.value = `Appointment #${appt.id} updated to ${status}.`;
    await refreshAll();
  } catch {
    errorMessage.value = "An error occurred while updating appointment status";
  } finally {
    loading.value = false;
  }
}

function openPrescriptionModal(appt) {
  selectedAppointmentId.value = appt.id;
  const existing = treatmentFor(appt.id);
  prescriptionForm.value = {
    prescriptions: existing?.prescriptions || "",
    notes: existing?.notes || "",
  };
  showPrescriptionModal.value = true;
}

async function savePrescription() {
  if (!selectedAppointmentId.value) return;

  loading.value = true;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    const res = await fetch(
      `${apiBase}/api/treatment/prescription/${selectedAppointmentId.value}`,
      {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(prescriptionForm.value),
      },
    );
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to save prescription";
      return;
    }

    successMessage.value = data.msg || "Prescription saved";
    showPrescriptionModal.value = false;
    await refreshAll();
  } catch {
    errorMessage.value = "An error occurred while saving prescription";
  } finally {
    loading.value = false;
  }
}

async function refreshAll() {
  loading.value = true;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    await fetchDoctors();
    await fetchUsersAndPatients();
    await fetchAllAppointments();
    await enrichTreatments();
  } catch (err) {
    errorMessage.value = err?.message || "Failed to load appointment logs";
  } finally {
    loading.value = false;
  }
}

onMounted(async () => {
  await refreshAll();
});
</script>

<template>
  <section>
    <h1>Appointment Logs</h1>
    <p>
      Single table view for doctor-patient appointments with quick status and
      prescription actions.
    </p>

    <p v-if="loading">Loading timeline...</p>
    <p v-if="errorMessage">{{ errorMessage }}</p>
    <p v-if="successMessage">{{ successMessage }}</p>

    <label>Status:</label>
    <select v-model="statusFilter">
      <option value="all">All</option>
      <option value="booked">Booked</option>
      <option value="completed">Completed</option>
      <option value="cancelled">Cancelled</option>
    </select>

    <label>Doctor:</label>
    <select v-model="doctorFilter">
      <option value="all">All</option>
      <option
        v-for="doc in doctors"
        :key="doc.doctor_id"
        :value="String(doc.doctor_id)"
      >
        {{ doc.name }} (#{{ doc.doctor_id }})
      </option>
    </select>

    <label>Patient:</label>
    <select v-model="patientFilter">
      <option value="all">All</option>
      <option
        v-for="p in patients"
        :key="p.patient_id"
        :value="String(p.patient_id)"
      >
        {{ p.username }} (#{{ p.patient_id }})
      </option>
    </select>

    <button class="btn btn-secondary btn-sm" @click="refreshAll" :disabled="loading">Refresh</button>

    <table v-if="!loading && filteredAppointments.length" class="table table-sm table-striped align-middle">
      <thead>
        <tr>
          <th>ID</th>
          <th>Doctor</th>
          <th>Patient</th>
          <th>Date</th>
          <th>Slot</th>
          <th>Status</th>
          <th>Status Actions</th>
          <th>Prescription</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="appt in filteredAppointments"
          :key="appt.id"
          :class="rowClass(appt.status)"
        >
          <td>#{{ appt.id }}</td>
          <td>{{ doctorName(appt.doctor_id) }}</td>
          <td>{{ patientName(appt.patient_id) }}</td>
          <td>{{ appt.date }}</td>
          <td>{{ appt.time_slot }}</td>
          <td>
            <span class="badge" :class="statusBadgeClass(appt.status)">
              {{ appt.status }}
            </span>
          </td>
          <td>
            <button
              class="action-link-btn me-2"
              :class="{ 'is-blocked': !canSetCompleted(appt) || loading }"
              @click="updateAppointmentStatus(appt, 'completed')"
              :disabled="!canSetCompleted(appt) || loading"
              :title="
                canSetCompleted(appt)
                  ? 'Set appointment as completed'
                  : 'Cancelled appointments cannot be marked completed'
              "
            >
              Set Completed
            </button>
            <button
              class="action-link-btn text-danger"
              :class="{ 'is-blocked': !canSetCancelled(appt) || loading }"
              @click="updateAppointmentStatus(appt, 'cancelled')"
              :disabled="!canSetCancelled(appt) || loading"
              :title="
                canSetCancelled(appt)
                  ? 'Cancel active appointment'
                  : 'Completed appointments cannot be cancelled'
              "
            >
              Set Cancelled
            </button>
          </td>
          <td>
            <button
              class="action-link-btn"
              :class="{ 'is-blocked': !canEditPrescription(appt) || loading }"
              @click="openPrescriptionModal(appt)"
              :disabled="!canEditPrescription(appt) || loading"
              :title="
                canEditPrescription(appt)
                  ? 'Add or edit prescription'
                  : 'Prescription can be edited only after appointment is completed'
              "
            >
              {{
                hasTreatment(appt.id) ? "Edit Prescription" : "Add Prescription"
              }}
            </button>
          </td>
        </tr>
      </tbody>
    </table>

    <p v-else-if="!loading">No appointments match filters.</p>

    <div v-if="showPrescriptionModal">
      <h2>Prescription Editor</h2>
      <form @submit.prevent="savePrescription">
        <input
          v-model="prescriptionForm.prescriptions"
          placeholder="Prescriptions"
          required
        />
        <input
          v-model="prescriptionForm.notes"
          placeholder="Notes (optional)"
        />
        <button type="submit" class="btn">Save</button>
        <button type="button" class="btn btn-secondary btn-sm" @click="showPrescriptionModal = false">
          Cancel
        </button>
      </form>
    </div>
  </section>
</template>

<style scoped>
.action-link-btn {
  border: 0;
  background: transparent;
  color: var(--bs-primary);
  padding: 0;
  text-decoration: none;
}

.action-link-btn:hover,
.action-link-btn:focus-visible {
  background: transparent;
  text-decoration: underline;
}

.action-link-btn.is-blocked {
  color: var(--bs-danger);
  cursor: not-allowed;
  opacity: 1;
  text-decoration: none;
}
</style>
