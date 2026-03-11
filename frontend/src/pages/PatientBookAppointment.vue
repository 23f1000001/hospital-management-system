<script setup>
import { onMounted, ref } from "vue";

const apiBase = "http://127.0.0.1:5000";

const departments = ref([]);
const doctors = ref([]);
const doctorSearch = ref("");
const selectedDepartment = ref("");
const selectedDoctorId = ref("");
const selectedDate = ref("");
const selectedTimeSlot = ref("");

const availabilityRows = ref([]);
const myAppointments = ref([]);
const loading = ref(false);
const errorMessage = ref("");
const selectedDoctorName = ref("");
const selectedDoctorFees = ref("");
const selectedDoctorSpecialization = ref("");
const selectedDoctorProfile = ref("");
const selectedDoctorDescription = ref("");
const patientId = ref(null);
const bookingMessage = ref("");

function getLoggedInUser() {
  const raw = localStorage.getItem("user");
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

async function fetchDepartments() {
  try {
    const res = await fetch(`${apiBase}/api/patient/departments`);
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Failed to fetch departments";
      return;
    }
    departments.value = Array.isArray(data) ? data : [];
  } catch {
    errorMessage.value = "An error occurred while fetching departments";
  }
}

async function fetchDoctors() {
  try {
    const params = new URLSearchParams();
    if (selectedDepartment.value) params.set("department", selectedDepartment.value);
    if (doctorSearch.value.trim()) params.set("q", doctorSearch.value.trim());

    const res = await fetch(`${apiBase}/api/patient/doctors/search?${params.toString()}`);
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Failed to fetch doctors";
      return;
    }
    doctors.value = (Array.isArray(data) ? data : []).filter((doc) => doc.active);
    if (doctors.value.length > 0 && !selectedDoctorId.value) {
      selectedDoctorId.value = String(doctors.value[0].doctor_id);
    }
    if (selectedDoctorId.value && !doctors.value.some((d) => String(d.doctor_id) === selectedDoctorId.value)) {
      selectedDoctorId.value = doctors.value.length ? String(doctors.value[0].doctor_id) : "";
    }
  } catch {
    errorMessage.value = "An error occurred while fetching doctors";
  }
}

async function resolvePatientId() {
  const user = getLoggedInUser();
  if (!user?.id) {
    errorMessage.value = "User session not found. Please login again.";
    return;
  }

  if (user.patient_id) {
    patientId.value = Number(user.patient_id);
    return;
  }

  try {
    const res = await fetch(`${apiBase}/api/patient/by-user/${user.id}`);
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Patient profile not found for current user";
      return;
    }
    patientId.value = Number(data.patient_id);
    const nextUser = { ...user, patient_id: patientId.value };
    localStorage.setItem("user", JSON.stringify(nextUser));
  } catch {
    errorMessage.value = "Failed to resolve patient profile";
  }
}

async function fetchMyAppointments() {
  if (!patientId.value) return;
  try {
    const res = await fetch(`${apiBase}/api/appointment/list/patient/${patientId.value}`);
    const data = await res.json();
    if (!res.ok) return;
    myAppointments.value = Array.isArray(data) ? data : [];
  } catch {
    // Keep booking flow working even if history fails to load.
  }
}

async function fetchAvailabilityForDate() {
  if (!selectedDate.value || !selectedDoctorId.value) return;
  loading.value = true;
  errorMessage.value = "";
  bookingMessage.value = "";
  selectedTimeSlot.value = "";
  try {
    const res = await fetch(
      `${apiBase}/api/doctor/${selectedDoctorId.value}/availability?date=${selectedDate.value}`,
    );
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to fetch availability";
      return;
    }
    availabilityRows.value = data.slots || [];
  } catch {
    errorMessage.value = "An error occurred while fetching availability";
  } finally {
    loading.value = false;
  }
}

async function getDoctorName() {
  if (!selectedDoctorId.value) return;
  try {
    const res = await fetch(`${apiBase}/api/doctor/${selectedDoctorId.value}/info`);
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to fetch doctor info";
      return;
    }
    selectedDoctorName.value = data.name || "Unknown Doctor";
    selectedDoctorFees.value = data.consult_fee || "N/A";
    selectedDoctorSpecialization.value = data.specialization || "General";
    selectedDoctorProfile.value = data.profile || "No profile added yet.";
    selectedDoctorDescription.value =
      data.description || "No doctor description added yet.";
  } catch {
    errorMessage.value = "An error occurred while fetching doctor info";
  }
}

function isBookable(slot) {
  return !!slot.is_available && !slot.is_booked;
}

async function bookSelectedSlot() {
  if (!patientId.value) {
    errorMessage.value = "Patient profile not loaded yet";
    return;
  }
  if (
    !selectedDoctorId.value ||
    !selectedDate.value ||
    !selectedTimeSlot.value
  ) {
    errorMessage.value = "Please select doctor, date and slot";
    return;
  }

  loading.value = true;
  errorMessage.value = "";
  bookingMessage.value = "";

  try {
    const res = await fetch(`${apiBase}/api/appointment/book`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        doctor_id: Number(selectedDoctorId.value),
        patient_id: Number(patientId.value),
        date: selectedDate.value,
        time_slot: selectedTimeSlot.value,
      }),
    });

    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Booking failed";
      return;
    }

    bookingMessage.value = `Booked successfully (appointment id: ${data.appointment_id})`;
    await fetchAvailabilityForDate();
    await fetchMyAppointments();
  } catch {
    errorMessage.value = "An error occurred while booking appointment";
  } finally {
    loading.value = false;
  }
}

async function onDoctorChange() {
  availabilityRows.value = [];
  selectedTimeSlot.value = "";
  await getDoctorName();
  if (selectedDate.value) {
    await fetchAvailabilityForDate();
  }
}

async function onFilterChange() {
  selectedDoctorId.value = "";
  availabilityRows.value = [];
  selectedTimeSlot.value = "";
  await fetchDoctors();
  await getDoctorName();
}

const statusPriority = {
  booked: 1,
  scheduled: 1,
  completed: 2,
  cancelled: 3,
};

function sortedAppointments() {
  return [...myAppointments.value].sort((a, b) => {
    const dateCmp = `${b.date} ${b.time_slot}`.localeCompare(`${a.date} ${a.time_slot}`);
    if (dateCmp !== 0) return dateCmp;
    return (statusPriority[a.status] || 9) - (statusPriority[b.status] || 9);
  });
}

onMounted(() => {
  fetchDepartments();
  fetchDoctors().then(() => getDoctorName());
  resolvePatientId().then(() => fetchMyAppointments());
});
</script>

<template>
  <section class="hms-page">
    <div class="mb-3">
      <h1 class="h5 mb-1">Book Appointment</h1>
      <p class="text-muted mb-0">Choose department, doctor, date, and an open slot.</p>
    </div>

    <div class="card mb-3">
      <div class="card-body">
        <div class="row g-2 align-items-end">
          <div class="col-12 col-md-4">
            <label class="form-label">Department</label>
            <select class="form-select" v-model="selectedDepartment" @change="onFilterChange">
              <option value="">All departments</option>
              <option v-for="d in departments" :key="d.name" :value="d.name">
                {{ d.name }} ({{ d.doctor_count }})
              </option>
            </select>
          </div>

          <div class="col-12 col-md-6">
            <label class="form-label">Find doctor</label>
            <input v-model="doctorSearch" class="form-control" placeholder="Search by name/email/specialization" />
          </div>

          <div class="col-12 col-md-2 d-grid">
            <button class="btn btn-secondary" @click="onFilterChange">Search</button>
          </div>
        </div>

        <div class="row g-2 mt-1">
          <div class="col-12 col-md-8">
            <label class="form-label">Doctor</label>
            <select class="form-select" v-model="selectedDoctorId" @change="onDoctorChange" :disabled="!doctors.length">
              <option value="" disabled>Select doctor</option>
              <option v-for="doc in doctors" :key="doc.doctor_id" :value="String(doc.doctor_id)">
                {{ doc.name }} ({{ doc.specialization || "General" }}) - fee {{ doc.consult_fee }}
              </option>
            </select>
          </div>
          <div class="col-12 col-md-4">
            <label class="form-label">Date</label>
            <input type="date" class="form-control" v-model="selectedDate" @change="fetchAvailabilityForDate" />
          </div>
        </div>
      </div>
    </div>

    <div class="row g-3">
      <div class="col-12 col-lg-5">
        <div class="card h-100">
          <div class="card-body">
            <h3 class="h6">Doctor Details</h3>
            <p class="mb-1"><strong>Name:</strong> {{ selectedDoctorName || "-" }}</p>
            <p class="mb-1"><strong>Department:</strong> {{ selectedDoctorSpecialization || "-" }}</p>
            <p class="mb-1"><strong>Consult Fee:</strong> {{ selectedDoctorFees || "-" }}</p>
            <p class="mb-1"><strong>Profile:</strong> {{ selectedDoctorProfile || "-" }}</p>
            <p class="mb-0"><strong>Description:</strong> {{ selectedDoctorDescription || "-" }}</p>
          </div>
        </div>
      </div>

      <div class="col-12 col-lg-7">
        <div class="card h-100">
          <div class="card-body">
            <h3 class="h6">Availability</h3>
            <p v-if="loading" class="text-muted small">Loading availability...</p>
            <p v-else-if="errorMessage" class="text-danger small">{{ errorMessage }}</p>
            <p v-else-if="bookingMessage" class="text-success small">{{ bookingMessage }}</p>

            <div class="table-responsive">
              <table class="table table-sm">
                <thead>
                  <tr><th>Time Slot</th><th>Status</th><th>Select</th></tr>
                </thead>
                <tbody>
                  <tr v-for="slot in availabilityRows" :key="slot.time_slot">
                    <td>{{ slot.time_slot }}</td>
                    <td>{{ isBookable(slot) ? "Open" : "Unavailable/Booked" }}</td>
                    <td>
                      <input
                        type="radio"
                        name="timeSlot"
                        :value="slot.time_slot"
                        v-model="selectedTimeSlot"
                        :disabled="!isBookable(slot)"
                      />
                    </td>
                  </tr>
                  <tr v-if="!availabilityRows.length">
                    <td colspan="3" class="text-muted small">No slots loaded for selected date.</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <button class="btn btn-primary btn-sm" @click="bookSelectedSlot" :disabled="loading">
              Book Selected Slot
            </button>
          </div>
        </div>
      </div>
    </div>

    <div class="card mt-3">
      <div class="card-body">
        <h2 class="h6">Patient Appointment Details</h2>
        <p v-if="!sortedAppointments().length" class="text-muted small">No appointments yet.</p>
        <div class="table-responsive" v-else>
          <table class="table table-sm">
            <thead>
              <tr>
                <th>Date</th>
                <th>Slot</th>
                <th>Doctor</th>
                <th>Department</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="appt in sortedAppointments()" :key="appt.id">
                <td>{{ appt.date }}</td>
                <td>{{ appt.time_slot }}</td>
                <td>{{ appt.doctor_name || `#${appt.doctor_id}` }}</td>
                <td>{{ appt.doctor_specialization || "-" }}</td>
                <td>{{ appt.status }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped></style>
