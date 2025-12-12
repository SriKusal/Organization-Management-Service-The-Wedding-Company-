"""
Validation service for comprehensive input validation and business rule enforcement.
"""
import re
import html
import logging
from typing import Optional, List, Dict, Any
from app.repositories.organization_repository import OrganizationRepository

logger = logging.getLogger(__name__)


class ValidationService:
    """Service for input validation, sanitization, and business rule enforcement."""
    
    # Security patterns for input validation
    DANGEROUS_PATTERNS = [
        r'<script[^>]*>.*?</script>',  # Script tags
        r'javascript:',               # JavaScript protocol
        r'on\w+\s*=',                # Event handlers
        r'<iframe[^>]*>.*?</iframe>', # Iframe tags
        r'<object[^>]*>.*?</object>', # Object tags
        r'<embed[^>]*>.*?</embed>',   # Embed tags
        r'<link[^>]*>',               # Link tags
        r'<meta[^>]*>',               # Meta tags
        r'<style[^>]*>.*?</style>',   # Style tags
        r'expression\s*\(',           # CSS expressions
        r'url\s*\(',                  # CSS url() functions
        r'@import',                   # CSS imports
    ]
    
    # SQL injection patterns
    SQL_INJECTION_PATTERNS = [
        r'(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|UNION|SCRIPT)\b)',
        r'(\b(OR|AND)\s+\d+\s*=\s*\d+)',
        r'(\b(OR|AND)\s+[\'"][^\'"]*[\'"])',
        r'(--|#|/\*|\*/)',
        r'(\bxp_\w+)',
        r'(\bsp_\w+)',
    ]
    
    # NoSQL injection patterns
    NOSQL_INJECTION_PATTERNS = [
        r'\$where',
        r'\$ne',
        r'\$gt',
        r'\$lt',
        r'\$regex',
        r'\$or',
        r'\$and',
        r'\$not',
        r'\$nor',
        r'\$exists',
        r'\$type',
        r'\$mod',
        r'\$all',
        r'\$size',
        r'\$elemMatch',
    ]
    
    def __init__(self, org_repository: Optional[OrganizationRepository] = None):
        """
        Initialize validation service.
        
        Args:
            org_repository: Optional organization repository instance
        """
        self.org_repository = org_repository or OrganizationRepository()
    
    def validate_organization_name_format(self, organization_name: str) -> Dict[str, Any]:
        """
        Validate organization name format and return validation result.
        
        Args:
            organization_name: Name to validate
            
        Returns:
            Dict with 'valid' boolean and 'errors' list
        """
        errors = []
        
        if not organization_name:
            errors.append("Organization name cannot be empty")
            return {'valid': False, 'errors': errors}
        
        # Strip whitespace
        name = organization_name.strip()
        
        if not name:
            errors.append("Organization name cannot be empty or whitespace only")
            return {'valid': False, 'errors': errors}
        
        # Check length constraints
        if len(name) < 1:
            errors.append("Organization name must be at least 1 character long")
        
        if len(name) > 100:
            errors.append("Organization name cannot exceed 100 characters")
        
        # Check allowed characters (alphanumeric, spaces, hyphens, underscores)
        if not re.match(r'^[a-zA-Z0-9\s\-_]+$', name):
            errors.append("Organization name can only contain letters, numbers, spaces, hyphens, and underscores")
        
        # Check for consecutive special characters
        if re.search(r'[-_\s]{2,}', name):
            errors.append("Organization name cannot contain consecutive special characters")
        
        # Check that it doesn't start or end with special characters
        if re.match(r'^[-_\s]', name) or re.search(r'[-_\s]$', name):
            errors.append("Organization name cannot start or end with special characters")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'sanitized_name': name if len(errors) == 0 else None
        }
    
    async def validate_organization_name_uniqueness(
        self, 
        organization_name: str, 
        exclude_current: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Validate that organization name is unique across all existing organizations.
        
        Args:
            organization_name: Name to validate
            exclude_current: Optional current name to exclude from uniqueness check (for updates)
            
        Returns:
            Dict with 'valid' boolean and 'errors' list
        """
        errors = []
        
        try:
            exists = await self.org_repository.organization_exists(organization_name)
            
            # If we're updating and the name is the same as current, it's valid
            if exists and exclude_current and organization_name == exclude_current:
                return {'valid': True, 'errors': []}
            
            if exists:
                errors.append(f"Organization name '{organization_name}' already exists")
            
            return {
                'valid': len(errors) == 0,
                'errors': errors
            }
            
        except Exception as e:
            logger.error(f"Error validating organization name uniqueness for {organization_name}: {str(e)}")
            errors.append("Unable to validate organization name uniqueness")
            return {'valid': False, 'errors': errors}
    
    def validate_email_format(self, email: str) -> Dict[str, Any]:
        """
        Validate email format.
        
        Args:
            email: Email address to validate
            
        Returns:
            Dict with 'valid' boolean and 'errors' list
        """
        errors = []
        
        if not email:
            errors.append("Email address cannot be empty")
            return {'valid': False, 'errors': errors}
        
        # Strip whitespace
        email = email.strip()
        
        if not email:
            errors.append("Email address cannot be empty or whitespace only")
            return {'valid': False, 'errors': errors}
        
        # Basic email format validation
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            errors.append("Invalid email address format")
        
        # Check length constraints
        if len(email) > 254:  # RFC 5321 limit
            errors.append("Email address cannot exceed 254 characters")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'sanitized_email': email.lower() if len(errors) == 0 else None
        }
    
    def validate_password_strength(self, password: str) -> Dict[str, Any]:
        """
        Validate password strength requirements.
        
        Args:
            password: Password to validate
            
        Returns:
            Dict with 'valid' boolean and 'errors' list
        """
        errors = []
        
        if not password:
            errors.append("Password cannot be empty")
            return {'valid': False, 'errors': errors}
        
        # Check length constraints
        if len(password) < 8:
            errors.append("Password must be at least 8 characters long")
        
        if len(password) > 128:
            errors.append("Password cannot exceed 128 characters")
        
        # Check for at least one letter
        if not re.search(r'[a-zA-Z]', password):
            errors.append("Password must contain at least one letter")
        
        # Check for at least one number
        if not re.search(r'\d', password):
            errors.append("Password must contain at least one number")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    
    def sanitize_organization_name(self, organization_name: str) -> str:
        """
        Sanitize organization name by removing dangerous characters and normalizing.
        
        Args:
            organization_name: Name to sanitize
            
        Returns:
            Sanitized organization name
        """
        if not organization_name:
            return ""
        
        # Strip whitespace
        name = organization_name.strip()
        
        # Replace multiple consecutive whitespace/special chars with single underscore
        name = re.sub(r'[-_\s]+', '_', name)
        
        # Remove any characters that aren't alphanumeric, hyphens, or underscores
        name = re.sub(r'[^a-zA-Z0-9\-_]', '', name)
        
        # Remove leading/trailing special characters
        name = re.sub(r'^[-_]+|[-_]+$', '', name)
        
        return name
    
    def sanitize_input_string(self, input_string: str, max_length: int = 1000) -> str:
        """
        Comprehensive input sanitization for security.
        
        Args:
            input_string: String to sanitize
            max_length: Maximum allowed length
            
        Returns:
            Sanitized string
        """
        if not input_string:
            return ""
        
        # Truncate to max length
        sanitized = input_string[:max_length]
        
        # HTML escape to prevent XSS
        sanitized = html.escape(sanitized)
        
        # Remove null bytes and control characters
        sanitized = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', sanitized)
        
        # Remove dangerous patterns
        for pattern in self.DANGEROUS_PATTERNS:
            sanitized = re.sub(pattern, '', sanitized, flags=re.IGNORECASE)
        
        # Strip whitespace
        sanitized = sanitized.strip()
        
        return sanitized
    
    def validate_against_injection_attacks(self, input_string: str) -> Dict[str, Any]:
        """
        Validate input against various injection attack patterns.
        
        Args:
            input_string: String to validate
            
        Returns:
            Dict with 'valid' boolean and 'errors' list
        """
        errors = []
        
        if not input_string:
            return {'valid': True, 'errors': []}
        
        # Check for SQL injection patterns
        for pattern in self.SQL_INJECTION_PATTERNS:
            if re.search(pattern, input_string, re.IGNORECASE):
                errors.append("Input contains potentially dangerous SQL patterns")
                break
        
        # Check for NoSQL injection patterns
        for pattern in self.NOSQL_INJECTION_PATTERNS:
            if re.search(pattern, input_string, re.IGNORECASE):
                errors.append("Input contains potentially dangerous NoSQL patterns")
                break
        
        # Check for dangerous HTML/JS patterns
        for pattern in self.DANGEROUS_PATTERNS:
            if re.search(pattern, input_string, re.IGNORECASE):
                errors.append("Input contains potentially dangerous script patterns")
                break
        
        # Check for path traversal attempts
        if re.search(r'\.\.[\\/]', input_string):
            errors.append("Input contains path traversal patterns")
        
        # Check for null bytes
        if '\x00' in input_string:
            errors.append("Input contains null bytes")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    
    def validate_and_sanitize_organization_name(self, organization_name: str) -> Dict[str, Any]:
        """
        Enhanced validation and sanitization for organization names.
        
        Args:
            organization_name: Name to validate and sanitize
            
        Returns:
            Dict with validation results and sanitized value
        """
        errors = []
        
        if not organization_name:
            errors.append("Organization name cannot be empty")
            return {'valid': False, 'errors': errors, 'sanitized_value': ''}
        
        # Security validation first
        security_validation = self.validate_against_injection_attacks(organization_name)
        if not security_validation['valid']:
            errors.extend(security_validation['errors'])
            return {'valid': False, 'errors': errors, 'sanitized_value': ''}
        
        # Sanitize the input
        sanitized = self.sanitize_input_string(organization_name, max_length=100)
        
        if not sanitized:
            errors.append("Organization name cannot be empty after sanitization")
            return {'valid': False, 'errors': errors, 'sanitized_value': ''}
        
        # Apply format validation to sanitized input
        format_validation = self.validate_organization_name_format(sanitized)
        
        return {
            'valid': format_validation['valid'],
            'errors': format_validation['errors'],
            'sanitized_value': format_validation.get('sanitized_name', sanitized)
        }
    
    def validate_and_sanitize_email(self, email: str) -> Dict[str, Any]:
        """
        Enhanced validation and sanitization for email addresses.
        
        Args:
            email: Email to validate and sanitize
            
        Returns:
            Dict with validation results and sanitized value
        """
        errors = []
        
        if not email:
            errors.append("Email address cannot be empty")
            return {'valid': False, 'errors': errors, 'sanitized_value': ''}
        
        # Security validation first
        security_validation = self.validate_against_injection_attacks(email)
        if not security_validation['valid']:
            errors.extend(security_validation['errors'])
            return {'valid': False, 'errors': errors, 'sanitized_value': ''}
        
        # Sanitize the input (but preserve email format)
        sanitized = email.strip()
        
        # Remove null bytes and control characters
        sanitized = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', sanitized)
        
        if not sanitized:
            errors.append("Email address cannot be empty after sanitization")
            return {'valid': False, 'errors': errors, 'sanitized_value': ''}
        
        # Apply format validation to sanitized input
        format_validation = self.validate_email_format(sanitized)
        
        return {
            'valid': format_validation['valid'],
            'errors': format_validation['errors'],
            'sanitized_value': format_validation.get('sanitized_email', sanitized)
        }
    
    def validate_password_security(self, password: str) -> Dict[str, Any]:
        """
        Enhanced password validation with security checks.
        
        Args:
            password: Password to validate
            
        Returns:
            Dict with validation results
        """
        errors = []
        
        if not password:
            errors.append("Password cannot be empty")
            return {'valid': False, 'errors': errors}
        
        # Check for null bytes and control characters
        if re.search(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', password):
            errors.append("Password contains invalid characters")
        
        # Apply strength validation
        strength_validation = self.validate_password_strength(password)
        if not strength_validation['valid']:
            errors.extend(strength_validation['errors'])
        
        # Check for common weak passwords
        weak_passwords = [
            'password', '123456', '123456789', 'qwerty', 'abc123',
            'password123', 'admin', 'letmein', 'welcome', 'monkey'
        ]
        
        if password.lower() in weak_passwords:
            errors.append("Password is too common and easily guessable")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    
    async def validate_create_organization_request(
        self, 
        organization_name: str, 
        admin_email: str, 
        admin_password: str
    ) -> Dict[str, Any]:
        """
        Comprehensive validation for organization creation request with enhanced security.
        
        Args:
            organization_name: Organization name to validate
            admin_email: Admin email to validate
            admin_password: Admin password to validate
            
        Returns:
            Dict with 'valid' boolean, 'errors' list, and sanitized values
        """
        all_errors = []
        sanitized_values = {}
        
        # Enhanced validation and sanitization for organization name
        name_validation = self.validate_and_sanitize_organization_name(organization_name)
        if not name_validation['valid']:
            all_errors.extend(name_validation['errors'])
        else:
            sanitized_values['organization_name'] = name_validation['sanitized_value']
            
            # Validate organization name uniqueness
            uniqueness_validation = await self.validate_organization_name_uniqueness(
                name_validation['sanitized_value']
            )
            if not uniqueness_validation['valid']:
                all_errors.extend(uniqueness_validation['errors'])
        
        # Enhanced validation and sanitization for email
        email_validation = self.validate_and_sanitize_email(admin_email)
        if not email_validation['valid']:
            all_errors.extend(email_validation['errors'])
        else:
            sanitized_values['admin_email'] = email_validation['sanitized_value']
        
        # Enhanced password validation with security checks
        password_validation = self.validate_password_security(admin_password)
        if not password_validation['valid']:
            all_errors.extend(password_validation['errors'])
        
        return {
            'valid': len(all_errors) == 0,
            'errors': all_errors,
            'sanitized_values': sanitized_values if len(all_errors) == 0 else {}
        }
    
    async def validate_update_organization_request(
        self, 
        current_organization_name: str, 
        new_organization_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Comprehensive validation for organization update request with enhanced security.
        
        Args:
            current_organization_name: Current organization name
            new_organization_name: New organization name (optional)
            
        Returns:
            Dict with 'valid' boolean, 'errors' list, and sanitized values
        """
        all_errors = []
        sanitized_values = {}
        
        # Validate and sanitize current organization name
        current_name_validation = self.validate_and_sanitize_organization_name(current_organization_name)
        if not current_name_validation['valid']:
            all_errors.extend(current_name_validation['errors'])
            return {'valid': False, 'errors': all_errors, 'sanitized_values': {}}
        
        sanitized_current_name = current_name_validation['sanitized_value']
        
        # Validate current organization name exists
        try:
            current_exists = await self.org_repository.organization_exists(sanitized_current_name)
            if not current_exists:
                all_errors.append(f"Organization '{sanitized_current_name}' not found")
                return {'valid': False, 'errors': all_errors, 'sanitized_values': {}}
        except Exception as e:
            logger.error(f"Error checking if organization exists: {str(e)}")
            all_errors.append("Unable to validate current organization")
            return {'valid': False, 'errors': all_errors, 'sanitized_values': {}}
        
        # If new name provided, validate it
        if new_organization_name:
            # Enhanced validation and sanitization for new organization name
            name_validation = self.validate_and_sanitize_organization_name(new_organization_name)
            if not name_validation['valid']:
                all_errors.extend(name_validation['errors'])
            else:
                sanitized_values['new_organization_name'] = name_validation['sanitized_value']
                
                # Validate new organization name uniqueness (excluding current name)
                uniqueness_validation = await self.validate_organization_name_uniqueness(
                    name_validation['sanitized_value'],
                    exclude_current=sanitized_current_name
                )
                if not uniqueness_validation['valid']:
                    all_errors.extend(uniqueness_validation['errors'])
        
        return {
            'valid': len(all_errors) == 0,
            'errors': all_errors,
            'sanitized_values': sanitized_values
        }
    
    def validate_mongodb_collection_name(self, collection_name: str) -> Dict[str, Any]:
        """
        Validate MongoDB collection name constraints.
        
        Args:
            collection_name: Collection name to validate
            
        Returns:
            Dict with 'valid' boolean and 'errors' list
        """
        errors = []
        
        if not collection_name:
            errors.append("Collection name cannot be empty")
            return {'valid': False, 'errors': errors}
        
        # MongoDB collection name constraints
        if len(collection_name) > 120:
            errors.append("Collection name cannot exceed 120 characters")
        
        # Cannot start with system. prefix
        if collection_name.startswith('system.'):
            errors.append("Collection name cannot start with 'system.'")
        
        # Cannot contain certain characters
        invalid_chars = ['$', ' ', '\0']
        for char in invalid_chars:
            if char in collection_name:
                errors.append(f"Collection name cannot contain '{char}' character")
        
        # Cannot be empty string
        if collection_name == '':
            errors.append("Collection name cannot be empty string")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }