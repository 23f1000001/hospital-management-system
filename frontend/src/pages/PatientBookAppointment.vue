<script setup>
import { onMounted, ref } from "vue";

const apiBase = "http://127.0.0.1:5000";

const doctors = ref([]);
const selectedDoctorId = ref("");
const selectedDate = ref("");
const selectedTimeSlot = ref("");

const availabilityRows = ref([]);
const loading = ref(false);
const errorMessage = ref("");
const selectedDoctorName = ref("");
const selectedDoctorFees = ref("");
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

async function fetchDoctors() {
  try {
    const res = await fetch(`${apiBase}/api/admin/doctorinfo`);
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Failed to fetch doctors";
      return;
    }
    doctors.value = Array.isArray(data) ? data : [];
    if (doctors.value.length > 0 && !selectedDoctorId.value) {
      selectedDoctorId.value = String(doctors.value[0].doctor_id);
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

  try {
    const res = await fetch(`${apiBase}/api/patient/by-user/${user.id}`);
    const data = await res.json();
    if (!res.ok) {
      patientId.value = user.id;
      bookingMessage.value =
        "Using user id as patient id fallback. Restart backend to enable exact patient mapping endpoint.";
      return;
    }
    patientId.value = data.patient_id;
  } catch {
    patientId.value = user.id;
    bookingMessage.value =
      "Using user id as patient id fallback. Restart backend to enable exact patient mapping endpoint.";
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
    const res = await fetch(
      `${apiBase}/api/doctor/${selectedDoctorId.value}/info`,
    );
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to fetch doctor info";
      return;
    }
    selectedDoctorName.value = data.name || "Unknown Doctor";
    selectedDoctorFees.value = data.consult_fee || "N/A";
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

onMounted(() => {
  fetchDoctors().then(() => getDoctorName());
  resolvePatientId();
});
</script>

<template>
  <section>
    <h1>Book Appointment</h1>
    <label>Doctor:</label>
    <select v-model="selectedDoctorId" @change="onDoctorChange">
      <option value="" disabled>Select doctor</option>
      <option
        v-for="doc in doctors"
        :key="doc.doctor_id"
        :value="String(doc.doctor_id)"
      >
        {{ doc.name }} ({{ doc.specialization || "General" }})
      </option>
    </select>

    <p>
      Selected doctor: {{ selectedDoctorName }} - consulting fees
      {{ selectedDoctorFees }}
    </p>

    <label>Date:</label>
    <input
      type="date"
      v-model="selectedDate"
      @change="fetchAvailabilityForDate"
    />

    <div v-if="loading">Loading availability...</div>
    <div v-else-if="errorMessage">{{ errorMessage }}</div>
    <div v-else-if="bookingMessage">{{ bookingMessage }}</div>
    <table v-else>
      <thead>
        <tr>
          <th>Time Slot</th>
          <th>Status</th>
          <th>Select</th>
        </tr>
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
      </tbody>
    </table>

    <button @click="bookSelectedSlot" :disabled="loading">
      Book Selected Slot
    </button>
  </section>
</template>

<style scoped></style>
