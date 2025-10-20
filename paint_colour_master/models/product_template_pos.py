from odoo import models, fields, api
from odoo.exceptions import ValidationError

class ProductTemplate(models.Model):
    _inherit = 'product.template'
    
    available_on_pos = fields.Boolean(
        string='Available on POS (Indexed)',
        default=True,
        index=True,
        help='Indexed field - Indicates if this product is available for sale through the Point of Sale.'
    )
    
    @api.constrains('available_in_pos')
    def _check_available_in_pos_required(self):
        """Ensure the standard 'Available in POS' field is always checked."""
        for record in self:
            if not record.available_in_pos:
                raise ValidationError(
                    "Product must be 'Available in POS'. "
                    "Please check the 'Available in POS' checkbox before saving."
                )
    
    @api.model_create_multi
    def create(self, vals_list):
        """Set defaults and validate during product creation."""
        for vals in vals_list:
            # Set default for custom indexed field if not provided
            if 'available_on_pos' not in vals:
                vals['available_on_pos'] = True
            
            # Set default for standard POS field if not provided
            if 'available_in_pos' not in vals:
                vals['available_in_pos'] = True
            
            # Validate: prevent creation if available_in_pos is explicitly False
            if 'available_in_pos' in vals and not vals['available_in_pos']:
                raise ValidationError(
                    "Cannot create product with 'Available in POS' unchecked. "
                    "This field must be enabled."
                )
        
        return super().create(vals_list)
    
    def write(self, vals):
        """Prevent unchecking the 'Available in POS' field during updates."""
        if 'available_in_pos' in vals and not vals['available_in_pos']:
            raise ValidationError(
                "Cannot uncheck 'Available in POS'. "
                "Products must always be available in POS."
            )
        
        return super().write(vals)