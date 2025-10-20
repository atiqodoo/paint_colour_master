from odoo import models, fields, api
import re
import logging

_logger = logging.getLogger(__name__)

class ProductTemplateNameAuto(models.Model):
    _inherit = 'product.template'

    base_product_name = fields.Char(
        string='Base Product Name',
        help='Product name without colour code or name. This is used to rebuild the full name.',
        store=True
    )

    @api.model_create_multi
    def create(self, vals_list):
        """Override create to auto-concatenate name with colour name and code."""
        for vals in vals_list:
            base_name = vals.get('name', '').strip()
            colour_code_id = vals.get('colour_code_id')
            
            if base_name and colour_code_id:
                # Strip any existing colour info first
                vals['base_product_name'] = self._strip_colour_info(base_name)
                colour_code = self.env['colour.code'].browse(colour_code_id)
                if colour_code and colour_code.code and colour_code.name:
                    vals['name'] = self._build_product_name(vals['base_product_name'], colour_code.code, colour_code.name)
                    _logger.debug("Created product name: %s", vals['name'])
                else:
                    vals['name'] = vals['base_product_name']
            elif base_name:
                vals['base_product_name'] = self._strip_colour_info(base_name)
            
        return super().create(vals_list)

    def write(self, vals):
        """Override write to auto-concatenate name with colour name and code on update."""
        # Disable onchange during write to prevent double processing
        for record in self:
            base_name = vals.get('name', record.base_product_name or record.name or '').strip()
            
            if 'name' in vals:
                # Strip colour info using the current colour code record
                current_colour = self.env['colour.code'].browse(vals.get('colour_code_id', record.colour_code_id.id))
                base_name = self._strip_colour_info_smart(vals['name'], current_colour)
                vals['base_product_name'] = base_name
            
            if 'colour_code_id' in vals or 'name' in vals:
                colour_code_id = vals.get('colour_code_id', record.colour_code_id.id)
                if colour_code_id:
                    colour_code = self.env['colour.code'].browse(colour_code_id)
                    if colour_code and colour_code.code and colour_code.name:
                        vals['name'] = self._build_product_name(base_name, colour_code.code, colour_code.name)
                        _logger.debug("Updated product name: %s", vals['name'])
                    else:
                        vals['name'] = base_name
                else:
                    vals['name'] = base_name
        
        return super().write(vals)

    def _strip_colour_info(self, name):
        """Remove colour code pattern [XXXXX] and colour name from the name.
        Strategy: Only remove the exact colour name if it matches the current colour_code.
        """
        if not name:
            return ""
        
        # Step 1: Remove colour code pattern [XXXXX]
        cleaned_name = re.sub(r'\s*\[[\w\-]+\]\s*', ' ', name)
        
        # Step 2: Clean up extra spaces
        cleaned_name = ' '.join(cleaned_name.split())
        
        # Step 3: Try to remove known colour name from the end
        # We'll check if the cleaned name ends with a known colour pattern
        # This is safer than trying to guess which words are colour names
        
        # For now, just remove [CODE] and return
        # The colour name will be added fresh when building
        return cleaned_name

    def _strip_colour_info_smart(self, name, colour_record):
        """Strip colour info using the actual colour record for accuracy."""
        if not name:
            return ""
        
        # Remove [CODE] pattern
        cleaned_name = re.sub(r'\s*\[[\w\-]+\]\s*', ' ', name)
        
        # If we have the colour record, remove its exact name
        if colour_record and colour_record.name:
            # Remove the exact colour name (case-insensitive)
            colour_name_pattern = re.escape(colour_record.name)
            cleaned_name = re.sub(rf'\s*{colour_name_pattern}\s*', ' ', cleaned_name, flags=re.IGNORECASE)
        
        # Clean up extra spaces
        cleaned_name = ' '.join(cleaned_name.split())
        
        return cleaned_name

    def _build_product_name(self, base_name, colour_code, colour_name):
        """Build product name with colour name and code: BASE NAME COLOUR_NAME [CODE]."""
        if not base_name or not colour_code or not colour_name:
            _logger.warning("Invalid input for _build_product_name")
            return base_name or ""
        
        clean_name = base_name.strip()
        parts = clean_name.split()
        suffixes = ['N/A', 'NA', 'TBD', 'TBC']
        
        # Check if last word is a suffix
        if parts and any(parts[-1].upper() == s for s in suffixes):
            suffix = parts[-1]
            base_without_suffix = ' '.join(parts[:-1]) if parts[:-1] else ""
            if base_without_suffix:
                # Format: BASE NAME COLOUR_NAME [CODE] SUFFIX
                return f"{base_without_suffix} {colour_name} [{colour_code}] {suffix}"
            return f"{colour_name} [{colour_code}] {suffix}"
        else:
            # Format: BASE NAME COLOUR_NAME [CODE]
            return f"{clean_name} {colour_name} [{colour_code}]"

    # REMOVED @api.onchange to prevent duplication during form input
    # Concatenation will only happen on save (create/write)