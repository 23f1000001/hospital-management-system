<script setup>
import { computed, onMounted, ref } from "vue";

const apiBase = "http://127.0.0.1:5000";
const slots = ref([
  "09:00",
  "10:00",
  "11:00",
  "14:00",
  "15:00",
  "16:00",
  "17:00",
]);
const availabilityRows = ref([]);
const loading = ref(false);
const errorMessage = ref("");
const selectedDate = ref("");
const doctorId = ref(null);

function todayIso() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

const isPastDateSelected = computed(
  () => !!selectedDate.value && selectedDate.value < todayIso(),
);

const availableCount = computed(
  () => availabilityRows.value.filter((slot) => slot.is_available).length,
);

const bookedCount = computed(
  () => availabilityRows.value.filter((slot) => slot.is_booked).length,
);

const explicitlyUnavailableCount = computed(
  () =>
    availabilityRows.value.filter(
      (slot) => !slot.is_booked && slot.is_available === false,
    ).length,
);

const selectedSlots = computed(() =>
  availabilityRows.value
    .filter((slot) => slot.is_available || slot.is_booked)
    .sort((a, b) => a.time_slot.localeCompare(b.time_slot)),
);

const slotMatrix = computed(() =>
  slots.value.map((timeSlot) => {
    const row = slotInfo(timeSlot);
    if (row?.is_booked) {
      return { timeSlot, state: "Booked", variant: "danger" };
    }
    if (row?.is_available) {
      return { timeSlot, state: "Available", variant: "success" };
    }
    if (row && row.is_available === false) {
      return { timeSlot, state: "Unavailable", variant: "secondary" };
    }
    return { timeSlot, state: "Not set", variant: "light" };
  }),
);

function getLoggedInUser() {
  const raw = localStorage.getItem("user");
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

async function resolveDoctorId() {
  const user = getLoggedInUser();
  if (!user?.id) {
    errorMessage.value = "User session not found. Please login again.";
    return false;
  }

  if (user.doctor_id) {
    doctorId.value = Number(user.doctor_id);
    return true;
  }

  try {
    const res = await fetch(`${apiBase}/api/doctor/by-user/${user.id}`);
    const data = await res.json();
    if (!res.ok || !data?.doctor_id) {
      errorMessage.value = data?.error || data?.msg || "Doctor profile not found for current user";
      return false;
    }

    doctorId.value = Number(data.doctor_id);
    const nextUser = { ...user, doctor_id: doctorId.value };
    localStorage.setItem("user", JSON.stringify(nextUser));
    return true;
  } catch {
    errorMessage.value = "Failed to resolve doctor profile";
    return false;
  }
}

async function fetchAvailabilityForDate() {
  if (!selectedDate.value || !doctorId.value) return;
  loading.value = true;
  errorMessage.value = "";
  try {
    const res = await fetch(
      `${apiBase}/api/doctor/${doctorId.value}/availability?date=${selectedDate.value}`,
    );
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to fetch availability";
      return;
    }
    availabilityRows.value = data.slots || [];
  } catch (err) {
    errorMessage.value = "An error occurred while fetching availability";
  } finally {
    loading.value = false;
  }
}

async function toggleSlotAvailability(timeSlot) {
  if (!selectedDate.value || !doctorId.value) return;
  errorMessage.value = "";

  if (isPastDateSelected.value) {
    errorMessage.value = "Cannot set availability for past dates";
    return;
  }

  const current = slotInfo(timeSlot);
  if (current?.is_booked) {
    errorMessage.value = "Booked slots cannot be changed";
    return;
  }

  const nextAvailability = !current?.is_available;

  try {
    const res = await fetch(
      `${apiBase}/api/doctor/${doctorId.value}/availability`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          date: selectedDate.value,
          time_slot: timeSlot,
          is_available: nextAvailability,
        }),
      },
    );
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to update availability";
      return;
    }
    await fetchAvailabilityForDate();
  } catch (err) {
    errorMessage.value = "An error occurred while updating availability";
  }
}

function slotInfo(timeSlot) {
  return availabilityRows.value.find((s) => s.time_slot === timeSlot);
}

onMounted(async () => {
  await resolveDoctorId();
});
</script>

<template>
  <section class="hms-page">
    <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3">
      <div>
        <h1 class="h5 mb-1">Doctor Availabilities</h1>
        <p class="text-muted mb-0">Select a date and set your slots for that day.</p>
      </div>
      <div class="w-auto">
        <label class="form-label small mb-1">Date</label>
        <input
          type="date"
          class="form-control"
          v-model="selectedDate"
          @change="fetchAvailabilityForDate"
        />
      </div>
    </div>

    <p v-if="errorMessage" class="text-danger small mb-3">{{ errorMessage }}</p>

    <div class="row g-3">
      <div class="col-12 col-lg-7">
        <div class="card h-100">
          <div class="card-body">
            <h2 class="h6 mb-3">Set Slot Availability</h2>

            <div
              v-for="slot in slots"
              :key="slot"
              class="d-flex align-items-center justify-content-between border rounded p-2 mb-2"
            >
              <div class="fw-semibold">{{ slot }}</div>

              <div class="d-flex align-items-center gap-2">
                <button
                  class="btn btn-outline-primary btn-sm"
                  @click="toggleSlotAvailability(slot)"
                  :disabled="slotInfo(slot)?.is_booked || !selectedDate || isPastDateSelected"
                >
                  {{ slotInfo(slot)?.is_available ? "Unset" : "Set Available" }}
                </button>

                <span
                  v-if="slotInfo(slot)?.is_booked"
                  class="badge text-bg-danger"
                >
                  Booked
                </span>
                <span
                  v-else-if="slotInfo(slot)?.is_available"
                  class="badge text-bg-success"
                >
                  Available
                </span>
                <span v-else class="badge text-bg-secondary">Not set</span>
              </div>
            </div>

            <p v-if="!selectedDate" class="text-muted small mb-0">
              Pick a date to load and edit slot availability.
            </p>
            <p v-else-if="isPastDateSelected" class="text-muted small mb-0">
              Past dates are read-only.
            </p>
          </div>
        </div>
      </div>

      <div class="col-12 col-lg-5">
        <div class="card mb-3">
          <div class="card-body">
            <h2 class="h6 mb-2">Selected Date Summary</h2>
            <p class="small text-muted mb-3">
              {{ selectedDate || "No date selected" }}
            </p>

            <div class="d-flex flex-wrap gap-2 mb-3">
              <span class="badge text-bg-success">Available: {{ availableCount }}</span>
              <span class="badge text-bg-danger">Booked: {{ bookedCount }}</span>
              <span class="badge text-bg-secondary">Unavailable: {{ explicitlyUnavailableCount }}</span>
            </div>

            <h3 class="h6 small text-uppercase text-muted mb-2">Chosen Slots</h3>
            <ul class="list-group list-group-flush mb-3">
              <li v-if="!selectedSlots.length" class="list-group-item px-0 text-muted small">
                No slots marked available/booked yet.
              </li>
              <li
                v-for="slot in selectedSlots"
                :key="`chosen-${slot.time_slot}`"
                class="list-group-item px-0 d-flex justify-content-between"
              >
                <span>{{ slot.time_slot }}</span>
                <span class="small" :class="slot.is_booked ? 'text-danger' : 'text-success'">
                  {{ slot.is_booked ? "Booked" : "Available" }}
                </span>
              </li>
            </ul>

            <h3 class="h6 small text-uppercase text-muted mb-2">All Slot States</h3>
            <div class="d-flex flex-wrap gap-2">
              <span
                v-for="slot in slotMatrix"
                :key="`matrix-${slot.timeSlot}`"
                class="badge"
                :class="`text-bg-${slot.variant}`"
              >
                {{ slot.timeSlot }}: {{ slot.state }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped></style>
