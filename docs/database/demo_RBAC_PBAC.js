// Mock data
const users = [
    { id: 1, name: "Super Admin", role: "SUPER_ADMIN", tenantId: null },
    { id: 2, name: "Tenant Admin", role: "TENANT_ADMIN", tenantId: 1 },
    { id: 3, name: "Broker A", role: "BROKER", tenantId: 1 },
];

const rolePermissions = {
    SUPER_ADMIN: [
        "tenant.read",
        "tenant.update",
        "user.manage",
        "role.manage",
        "policy.manage",
        "listing.create",
        "listing.read",
        "listing.update",
        "listing.delete",
        "client.create",
        "client.read",
        "client.update",
        "client.delete",
        "booking.create",
        "booking.read",
        "booking.update",
        "booking.delete",
    ],
    TENANT_ADMIN: [
        "tenant.read",
        "tenant.update",
        "user.manage",
        "role.manage",
        "policy.manage",
        "listing.create",
        "listing.read",
        "listing.update",
        "listing.delete",
        "client.create",
        "client.read",
        "client.update",
        "client.delete",
        "booking.create",
        "booking.read",
        "booking.update",
        "booking.delete",
    ],
    BROKER: [
        "listing.read",
        "client.create",
        "client.read",
        "client.update",
        "booking.create",
        "booking.read",
        "booking.update",
    ],
};

// PBAC policies
const policies = [
    {
        targetType: "role",
        targetId: "BROKER",
        resource: "client",
        actions: ["read", "update"],
        effect: "allow",
        conditions: { scope: "own" }, // chỉ client của chính broker đó
    },
    {
        targetType: "role",
        targetId: "TENANT_ADMIN",
        resource: "listing",
        actions: ["create", "read", "update", "delete"],
        effect: "allow",
        conditions: { scope: "tenant" }, // trong tenant hiện tại
    },
    {
        targetType: "role",
        targetId: "BROKER",
        resource: "role",
        actions: ["delete"],
        effect: "deny",
        conditions: { scope: "global" },
    },
    {
        targetType: "user",
        targetId: 2,
        resource: "role",
        actions: ["read", "update"],
        effect: "allow",
        conditions: { scope: "tenant" }, // user 2 được sửa role trong tenant 1
    },
    {
        targetType: "tenant",
        targetId: 1,
        resource: "listing",
        actions: ["read"],
        effect: "allow",
        conditions: { scope: "tenant" }, // mọi user trong tenant 1 được đọc listing tenant 1
    },
    {
        targetType: "tenant",
        targetId: 1,
        resource: "role",
        actions: ["read", "update"],
        effect: "allow",
        conditions: { scope: "tenant", excludeSystemRoles: true }, // tenant admin chỉ sửa role tenant, không sửa role hệ thống
    }
];

function hasRBAC(user, permissionCode) {
    const perms = rolePermissions[user.role] || [];
    return perms.includes(permissionCode);
}

function isSystemRole(record) {
    return record && record.isSystem === true;
}

function hasPBAC(user, action, resource, record = {}) {
    // Super Admin bypass
    if (user.role === "SUPER_ADMIN") return true;

    const matchedPolicies = policies.filter(
        (p) =>
            (
                (p.targetType === "role" && p.targetId === user.role) ||
                (p.targetType === "user" && p.targetId === user.id) ||
                (p.targetType === "tenant" && p.targetId === user.tenantId)
            ) &&
            p.resource === resource &&
            p.actions.includes(action)
    );

    if (matchedPolicies.length === 0) return false;

    for (const policy of matchedPolicies) {
        if (policy.effect === "deny") return false;

        if (policy.conditions.scope === "tenant") {
            if (record.tenantId !== user.tenantId) return false;
        }

        if (policy.conditions.scope === "own") {
            if (record.ownerUserId !== user.id) return false;
        }

        if (resource === "role") {
            if (record.code === "SUPER_ADMIN") return false;
            if (isSystemRole(record) || policy.conditions.excludeSystemRoles) {
                if (isSystemRole(record)) return false;
            }
            if (record.tenantId !== user.tenantId && record.tenantId !== null) return false;
        }
    }

    return true;
}

function can(user, permissionCode, resource, action, record) {
    // RBAC check
    if (!hasRBAC(user, permissionCode)) {
        return { ok: false, reason: "RBAC_DENIED" };
    }

    // PBAC check
    if (!hasPBAC(user, action, resource, record)) {
        return { ok: false, reason: "PBAC_DENIED" };
    }

    return { ok: true };
}

// Example records
const clientRecord = {
    id: 101,
    tenantId: 1,
    ownerUserId: 3,
};

const otherClientRecord = {
    id: 102,
    tenantId: 1,
    ownerUserId: 99,
};

const listingRecord = {
    id: 201,
    tenantId: 1,
    ownerUserId: 3,
};

const tenantRoleRecord = {
    id: 301,
    tenantId: 1,
    code: "CUSTOM_AGENT",
    isSystem: false,
};

const systemRoleRecord = {
    id: 302,
    tenantId: null,
    code: "SUPER_ADMIN",
    isSystem: true,
};

// Test cases
console.log(
    "Broker update own client:",
    can(users[2], "client.update", "client", "update", clientRecord)
);

console.log(
    "Broker update other client:",
    can(users[2], "client.update", "client", "update", otherClientRecord)
);

console.log(
    "Tenant admin read role in tenant:",
    can(users[1], "role.manage", "role", "read", tenantRoleRecord)
);

console.log(
    "Tenant admin update tenant role:",
    can(users[1], "role.manage", "role", "update", tenantRoleRecord)
);

console.log(
    "Tenant admin update system role:",
    can(users[1], "role.manage", "role", "update", systemRoleRecord)
);

console.log(
    "Broker delete role:",
    can(users[2], "role.delete", "role", "delete", tenantRoleRecord)
);

console.log(
    "Super admin delete role:",
    can(users[0], "role.delete", "role", "delete", systemRoleRecord)
);