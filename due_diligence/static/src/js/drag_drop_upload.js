/** @odoo-module **/

import { Component, onWillStart, onMounted } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class DragDropUpload extends Component {
    static template = "due_diligence.DragDropUpload";
    
    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        
        onMounted(() => {
            this.initDragDrop();
        });
    }
    
    initDragDrop() {
        // Cari elemen list view
        const listView = document.querySelector('.drag-drop-list .o_list_view');
        if (!listView) {
            console.warn('List view not found');
            return;
        }
        
        console.log('Drag & Drop initialized');
        
        // Prevent default
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            listView.addEventListener(eventName, (e) => {
                e.preventDefault();
                e.stopPropagation();
            });
        });
        
        // Highlight
        listView.addEventListener('dragenter', () => {
            listView.style.border = '2px dashed #714B67';
            listView.style.backgroundColor = '#f8f4f8';
        });
        
        listView.addEventListener('dragleave', (e) => {
            if (!listView.contains(e.relatedTarget)) {
                listView.style.border = '1px solid #dee2e6';
                listView.style.backgroundColor = 'transparent';
            }
        });
        
        // Handle drop
        listView.addEventListener('drop', async (e) => {
            listView.style.border = '1px solid #dee2e6';
            listView.style.backgroundColor = 'transparent';
            
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                await this.handleFiles(files);
            }
        });
    }
    
    async handleFiles(files) {
        const wizardId = this.env.model.root.resId;
        let uploadedCount = 0;
        
        for (const file of files) {
            try {
                // Validasi file
                const ext = file.name.split('.').pop().toLowerCase();
                const allowedExts = ['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx', 'xls', 'xlsx'];
                
                if (!allowedExts.includes(ext)) {
                    this.notification.add(`${file.name}: Unsupported format`, { type: 'warning' });
                    continue;
                }
                
                if (file.size > 250 * 1024 * 1024) {
                    this.notification.add(`${file.name}: File too large (max 250MB)`, { type: 'warning' });
                    continue;
                }
                
                // Read file
                const fileData = await this.readFileAsBase64(file);
                
                // Create file record
                await this.orm.call(
                    'bulk.upload.wizard',
                    'action_add_file',
                    [wizardId, {
                        filename: file.name,
                        file_data: fileData,
                        file_size: file.size,
                    }]
                );
                
                uploadedCount++;
                
            } catch (error) {
                console.error('Error uploading file:', error);
                this.notification.add(`Error uploading ${file.name}`, { type: 'danger' });
            }
        }
        
        if (uploadedCount > 0) {
            // Refresh view
            await this.env.model.root.load();
            this.notification.add(`${uploadedCount} file(s) uploaded`, { type: 'success' });
        }
    }
    
    readFileAsBase64(file) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = (e) => {
                resolve(e.target.result.split(',')[1]);
            };
            reader.onerror = reject;
            reader.readAsDataURL(file);
        });
    }
}

// Register sebagai widget
export const dragDropUploadWidget = {
    component: DragDropUpload,
};

registry.category("view_widgets").add("drag_drop_upload", dragDropUploadWidget);