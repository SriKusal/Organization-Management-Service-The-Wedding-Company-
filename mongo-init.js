// MongoDB initialization script for Docker
// This script runs when the MongoDB container starts for the first time

// Switch to the application database
db = db.getSiblingDB('organization_management');

// Create collections with proper indexes
db.createCollection('organizations');
db.createCollection('admin_users');

// Create indexes for optimal performance
db.organizations.createIndex({ "organization_name": 1 }, { unique: true });
db.organizations.createIndex({ "collection_name": 1 }, { unique: true });
db.organizations.createIndex({ "created_at": 1 });

db.admin_users.createIndex({ "email": 1 }, { unique: true });
db.admin_users.createIndex({ "organization_id": 1 });
db.admin_users.createIndex({ "created_at": 1 });

print("Database initialization completed successfully");