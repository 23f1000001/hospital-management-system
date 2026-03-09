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
});
const addForm = ref({
  user_id: null,
  name: "",
  email: "",
});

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
  };
  showAddModal.value = false;
  showUpdateModal.value = true;
}
async function updateUser() {
  try {
    const res = await fetch(
      "http://127.0.0.1:5000/api/admin/userinfo/" + selectedUserId.value,
      {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(updateForm.value),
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
  };
  showUpdateModal.value = false;
  showAddModal.value = true;
}

async function addUser() {
  try {
    const res = await fetch("http://127.0.0.1:5000/api/admin/userinfo/add", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(addForm.value),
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
  <h1>Admin User Management</h1>
  <p>
    Here you can manage user profiles, including adding new users, updating
    existing profiles
  </p>
  <li v-for="user in users" :key="user.user_id">
    #{{ user.user_id }} - {{ user.username }} - {{ user.email }} -
    <button @click="openUpdateModal(user)">Edit</button> -
    <button @click="deleteUser(user.user_id)">Delete</button>
  </li>
  <div v-if="showUpdateModal">
    <h2>Update User</h2>
    <form @submit.prevent="updateUser">
      <input v-model="updateForm.name" placeholder="Name" required />
      <input v-model="updateForm.email" placeholder="Email" required />
      <button type="submit">Update</button>
      <button type="button" @click="showUpdateModal = false">Cancel</button>
    </form>
  </div>
  <div>
    <button @click="fetchUsers">Refresh List</button>
    <p v-if="errorMessage">{{ errorMessage }}</p>
    <button @click="openNewUserModal">Add New User</button>
    <div v-if="showAddModal">
      <h2>Add New User</h2>
      <form @submit.prevent="addUser">
        <input v-model="addForm.user_id" placeholder="User ID" readonly />
        <input v-model="addForm.name" placeholder="Name" required />
        <input v-model="addForm.email" placeholder="Email" required />
        <button type="submit">Add</button>
        <button type="button" @click="showAddModal = false">Cancel</button>
      </form>
    </div>
  </div>
</template>
