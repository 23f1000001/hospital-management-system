<script setup>
import { computed, onMounted, ref } from "vue";

const users = ref([]);
const loading = ref(false);
const errorMessage = ref("");
const showUpdateModal = ref(false);
const showAddModal = ref(false);
const selectedUserId = ref(null);
const updateForm = ref({
  name: "",
  email: "",
  password: "",
  contact_number: "",
  address: "",
  gender: "",
  dob: "",
});
const addForm = ref({
  user_id: null,
  name: "",
  email: "",
  password: "",
  confirmPassword: "",
  contact_number: "",
  address: "",
  gender: "",
  dob: "",
});

function isBlank(value) {
  return !String(value || "").trim();
}

function nameError(value) {
  return isBlank(value) ? "Name is required." : "";
}

function emailError(value) {
  const v = String(value || "").trim();
  if (!v) return "Email is required.";
  return v.includes("@") ? "" : "Enter a valid email address.";
}

function formHasErrors(form) {
  return !!(nameError(form.name) || emailError(form.email));
}

function updateFormHasErrors(form) {
  const p = String(form.password || "").trim();
  const passwordErr = p && p.length < 6 ? "Password must be at least 6 characters." : "";
  return !!(nameError(form.name) || emailError(form.email) || passwordErr);
}

function passwordError(value) {
  const v = String(value || "");
  if (!v.trim()) return "Password is required.";
  return v.trim().length >= 6 ? "" : "Password must be at least 6 characters.";
}

function confirmPasswordError(passwordValue, confirmValue) {
  const p = String(passwordValue || "");
  const c = String(confirmValue || "");
  if (!c.trim()) return "Confirm password is required.";
  return p === c ? "" : "Passwords do not match.";
}

function addFormHasErrors(form) {
  return !!(
    nameError(form.name) ||
    emailError(form.email) ||
    passwordError(form.password) ||
    confirmPasswordError(form.password, form.confirmPassword)
  );
}

function normalizeUserPayload(form) {
  return {
    ...form,
    name: String(form.name || "").trim(),
    email: String(form.email || "").trim().toLowerCase(),
    password: String(form.password || "").trim(),
    contact_number: String(form.contact_number || "").trim(),
    address: String(form.address || "").trim(),
    gender: String(form.gender || "").trim().toLowerCase(),
    dob: String(form.dob || "").trim(),
  };
}

const nextAvailableUserId = computed(() => {
  if (!users.value.length) return 1;
  const maxId = Math.max(
    ...users.value.map((user) => Number(user.user_id) || 0),
  );
  return maxId + 1;
});

async function fetchUsers() {
  loading.value = true;
  errorMessage.value = "";

  try {
    const res = await fetch("http://127.0.0.1:5000/api/admin/userinfo");
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Failed to fetch users";
      return;
    }
    users.value = data;
  } catch (err) {
    errorMessage.value = "An error occurred while fetching users";
  } finally {
    loading.value = false;
  }
}

async function deleteUser(id) {
  try {
    const res = await fetch("http://127.0.0.1:5000/api/admin/userinfo/" + id, {
      method: "DELETE",
    });
    if (!res.ok) {
      const data = await res.json();
      errorMessage.value = data.error || data.msg || "Failed to delete user";
      return;
    }
  } catch (err) {
    errorMessage.value = "An error occurred while deleting user";
  } finally {
    fetchUsers();
  }
}

function openUpdateModal(user) {
  selectedUserId.value = user.user_id;
  errorMessage.value = "";
  updateForm.value = {
    name: user.username,
    email: user.email,
    password: "",
    contact_number: user.contact_number || "",
    address: user.address || "",
    gender: user.gender || "",
    dob: user.dob || "",
  };
  showAddModal.value = false;
  showUpdateModal.value = true;
}
async function updateUser() {
  try {
    const payload = normalizeUserPayload(updateForm.value);
    const res = await fetch(
      "http://127.0.0.1:5000/api/admin/userinfo/" + selectedUserId.value,
      {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      },
    );

    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Failed to update user";
      return;
    }

    showUpdateModal.value = false;
    fetchUsers();
  } catch (err) {
    errorMessage.value = "An error occurred while updating user";
  }
}
function openNewUserModal() {
  selectedUserId.value = null;
  errorMessage.value = "";
  addForm.value = {
    user_id: nextAvailableUserId.value,
    name: "",
    email: "",
    password: "",
    confirmPassword: "",
    contact_number: "",
    address: "",
    gender: "",
    dob: "",
  };
  showUpdateModal.value = false;
  showAddModal.value = true;
}

async function addUser() {
  try {
    const payload = normalizeUserPayload(addForm.value);
    const res = await fetch("http://127.0.0.1:5000/api/admin/userinfo/add", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Failed to add user";
      return;
    }
  } catch (err) {
    errorMessage.value = "An error occurred while adding user";
  } finally {
    showAddModal.value = false;
    fetchUsers();
  }
}

onMounted(() => {
  fetchUsers();
});
</script>

<template>
  <section class="hms-page">
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
      <div>
        <h1 class="h5 mb-1">Admin User Management</h1>
        <p class="text-muted mb-0">Manage user profiles with simple CRUD actions.</p>
      </div>
      <div class="d-flex gap-2">
        <button class="btn btn-secondary btn-sm" @click="fetchUsers">Refresh</button>
        <button class="btn btn-primary btn-sm" @click="openNewUserModal">Add User</button>
      </div>
    </div>

    <p v-if="errorMessage" class="text-danger small">{{ errorMessage }}</p>

    <div class="card mb-3">
      <div class="card-body">
        <div class="table-responsive">
          <table class="table table-sm">
            <thead>
              <tr>
                <th>ID</th>
                <th>Name</th>
                <th>Email</th>
                <th>Role</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="user in users" :key="user.user_id">
                <td>{{ user.user_id }}</td>
                <td>{{ user.username }}</td>
                <td>{{ user.email }}</td>
                <td>
                  <span class="badge text-bg-secondary text-uppercase">{{ user.role || "user" }}</span>
                </td>
                <td class="d-flex gap-2">
                  <button class="btn btn-outline-primary btn-sm" @click="openUpdateModal(user)">Edit</button>
                  <button class="btn btn-outline-danger btn-sm" @click="deleteUser(user.user_id)">Delete</button>
                </td>
              </tr>
              <tr v-if="!users.length && !loading">
                <td colspan="5" class="text-muted">No users found.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div v-if="showUpdateModal" class="card mb-3">
      <div class="card-body">
        <h2 class="h6">Update User</h2>
        <form @submit.prevent="updateUser" class="row g-2">
          <div class="col-12 col-md-6">
            <input v-model="updateForm.name" class="form-control" placeholder="Name" required />
            <div v-if="nameError(updateForm.name)" class="text-danger small mt-1">{{ nameError(updateForm.name) }}</div>
          </div>
          <div class="col-12 col-md-6">
            <input v-model="updateForm.email" class="form-control" placeholder="Email" required />
            <div v-if="emailError(updateForm.email)" class="text-danger small mt-1">{{ emailError(updateForm.email) }}</div>
          </div>
          <div class="col-12 col-md-6">
            <input v-model="updateForm.password" type="password" class="form-control" placeholder="New Password (optional)" />
            <div v-if="String(updateForm.password || '').trim() && String(updateForm.password || '').trim().length < 6" class="text-danger small mt-1">
              Password must be at least 6 characters.
            </div>
          </div>
          <div class="col-12 col-md-6">
            <input v-model="updateForm.contact_number" class="form-control" placeholder="Contact Number (optional)" />
          </div>
          <div class="col-12 col-md-6">
            <select v-model="updateForm.gender" class="form-select">
              <option value="">Gender (optional)</option>
              <option value="male">Male</option>
              <option value="female">Female</option>
              <option value="other">Other</option>
            </select>
          </div>
          <div class="col-12 col-md-6">
            <input v-model="updateForm.dob" type="date" class="form-control" placeholder="DOB (optional)" />
          </div>
          <div class="col-12">
            <input v-model="updateForm.address" class="form-control" placeholder="Address (optional)" />
          </div>
          <div class="col-12 d-flex gap-2">
            <button type="submit" class="btn btn-primary btn-sm" :disabled="updateFormHasErrors(updateForm)">Update</button>
            <button type="button" class="btn btn-secondary btn-sm" @click="showUpdateModal = false">Cancel</button>
          </div>
        </form>
      </div>
    </div>

    <div v-if="showAddModal" class="card">
      <div class="card-body">
        <h2 class="h6">Add New User</h2>
        <form @submit.prevent="addUser" class="row g-2">
          <div class="col-12 col-md-6">
            <input v-model="addForm.user_id" class="form-control" placeholder="User ID" readonly />
          </div>
          <div class="col-12 col-md-6">
            <input v-model="addForm.name" class="form-control" placeholder="Name" required />
            <div v-if="nameError(addForm.name)" class="text-danger small mt-1">{{ nameError(addForm.name) }}</div>
          </div>
          <div class="col-12">
            <input v-model="addForm.email" class="form-control" placeholder="Email" required />
            <div v-if="emailError(addForm.email)" class="text-danger small mt-1">{{ emailError(addForm.email) }}</div>
          </div>
          <div class="col-12 col-md-6">
            <input v-model="addForm.password" type="password" class="form-control" placeholder="Password" required />
            <div v-if="passwordError(addForm.password)" class="text-danger small mt-1">{{ passwordError(addForm.password) }}</div>
          </div>
          <div class="col-12 col-md-6">
            <input v-model="addForm.confirmPassword" type="password" class="form-control" placeholder="Confirm Password" required />
            <div v-if="confirmPasswordError(addForm.password, addForm.confirmPassword)" class="text-danger small mt-1">{{ confirmPasswordError(addForm.password, addForm.confirmPassword) }}</div>
          </div>
          <div class="col-12 col-md-6">
            <input v-model="addForm.contact_number" class="form-control" placeholder="Contact Number (optional)" />
          </div>
          <div class="col-12 col-md-6">
            <select v-model="addForm.gender" class="form-select">
              <option value="">Gender (optional)</option>
              <option value="male">Male</option>
              <option value="female">Female</option>
              <option value="other">Other</option>
            </select>
          </div>
          <div class="col-12 col-md-6">
            <input v-model="addForm.dob" type="date" class="form-control" placeholder="DOB (optional)" />
          </div>
          <div class="col-12">
            <input v-model="addForm.address" class="form-control" placeholder="Address (optional)" />
          </div>
          <div class="col-12 d-flex gap-2">
            <button type="submit" class="btn btn-primary btn-sm" :disabled="addFormHasErrors(addForm)">Add</button>
            <button type="button" class="btn btn-secondary btn-sm" @click="showAddModal = false">Cancel</button>
          </div>
        </form>
      </div>
    </div>
  </section>
</template>
