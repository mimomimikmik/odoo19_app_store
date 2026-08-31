/** @odoo-module **/

import { Component, useState, onMounted, onWillUnmount, useRef } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";
import { _t } from "@web/core/l10n/translation";

export class DragDropUpload extends Component {
    static template = "due_diligence.DragDropUpload";
    static props = {
        ...standardWidgetProps,
    };

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.dropZoneRef = useRef("dropZone");
        this.fileInputRef = useRef("fileInput");
        
        this.state = useState({
            isDragging: false,
            files: [],
        });

        this.setupDropZone();
    }

    setupDropZone() {
        onMounted(() => {
            const dropZone = this.dropZoneRef.el;
            if (!dropZone) return;

            // Prevent default drag behaviors
            ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
                dropZone.addEventListener(eventName, (e) => {
                    e.preventDefault();
                    e.stopPropagation();
                });
            });

            // Highlight drop zone on drag over
            dropZone.addEventListener('dragenter', () => {
                this.state.isDragging = true;
                dropZone.style.borderColor = '#714B67';
                dropZone.style.backgroundColor = '#f0e8f0';
            });

            dropZone.addEventListener('dragleave', (e) => {
                if (!dropZone.contains(e.relatedTarget)) {
                    this.state.isDragging = false;
                    dropZone.style.borderColor = '#ced4da';
                    dropZone.style.backgroundColor = '#f8f9fa';
                }
            });

            dropZone.addEventListener('drop', (e) => {
                this.state.isDragging = false;
                dropZone.style.borderColor = '#ced4da';
                dropZone.style.backgroundColor = '#f8f9fa';
                
                const files = e.dataTransfer.files;
                if (files.length > 0) {
                    this.handleFiles(files);
                }
            });

            // Handle click to browse
            dropZone.addEventListener('click', () => {
                const fileInput = this.fileInputRef.el;
                if (fileInput) {
                    fileInput.click();
                }
            });

            // Handle file input change
            const fileInput = this.fileInputRef.el;
            if (fileInput) {
                fileInput.addEventListener('change', (e) => {
                    if (e.target.files.length > 0) {
                        this.handleFiles(e.target.files);
                    }
                    e.target.value = '';
                });
            }
        });

        onWillUnmount(() => {});
    }

    async handleFiles(files) {
        const wizardId = this.props.record.resId;
        let uploadedCount = 0;
        let errors = [];

        for (const file of files) {
            try {
                // Validate file size (max 250MB)
                if (file.size > 250 * 1024 * 1024) {
                    errors.push(`${file.name}: File too large (max 250MB)`);
                    continue;
                }

                // Validate file type
                const ext = file.name.split('.').pop().toLowerCase();
                const allowedExts = ['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx', 'xls', 'xlsx'];
                
                if (!allowedExts.includes(ext)) {
                    errors.push(`${file.name}: Unsupported file format. Supported: ${allowedExts.join(', ')}`);
                    continue;
                }

                // Read file as base64
                const fileData = await this.readFileAsBase64(file);
                
                // Create file record via ORM
                const result = await this.orm.call(
                    'bulk.upload.wizard',
                    'action_add_file',
                    [wizardId, {
                        filename: file.name,
                        file_data: fileData,
                        file_size: file.size,
                    }]
                );
                
                if (result) {
                    uploadedCount++;
                }
                
            } catch (error) {
                errors.push(`${file.name}: ${error.message}`);
                console.error('Error uploading file:', error);
            }
        }

        if (uploadedCount > 0) {
            await this.props.record.load();
            this.notification.add(
                _t('Successfully uploaded %s file(s)', uploadedCount),
                { type: 'success' }
            );
        }

        if (errors.length > 0) {
            const errorMsg = errors.join('\n');
            if (uploadedCount === 0) {
                this.notification.add(
                    _t('Upload failed:\n%s', errorMsg),
                    { type: 'danger' }
                );
            } else {
                this.notification.add(
                    _t('Upload completed with errors:\n%s', errorMsg),
                    { type: 'warning' }
                );
            }
        }
    }

    readFileAsBase64(file) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = (e) => {
                const base64 = e.target.result.split(',')[1];
                resolve(base64);
            };
            reader.onerror = reject;
            reader.readAsDataURL(file);
        });
    }
}

// Register widget
export const dragDropUploadWidget = {
    component: DragDropUpload,
};

registry.category("view_widgets").add("drag_drop_upload", dragDropUploadWidget);