/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";
import { _t } from "@web/core/l10n/translation";

// ================================================================
// SIMPLE CHART
// ================================================================

class SimpleChart {
    constructor(canvas, config) {
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d');
        this.config = config;
        this.draw();
    }

    draw() {
        const ctx = this.ctx;
        const { type, data } = this.config;
        const rect = this.canvas.parentElement.getBoundingClientRect();
        const width = rect.width || 400;
        const height = 250;
        
        this.canvas.width = width;
        this.canvas.height = height;
        ctx.clearRect(0, 0, width, height);

        if (type === 'bar') {
            this.drawBarChart(ctx, data, width, height);
        } else if (type === 'pie') {
            this.drawPieChart(ctx, data, width, height);
        } else if (type === 'doughnut') {
            this.drawDoughnutChart(ctx, data, width, height);
        } else if (type === 'line') {
            this.drawLineChart(ctx, data, width, height);
        }
    }

    drawBarChart(ctx, data, width, height) {
        const padding = 40;
        const chartWidth = width - padding * 2;
        const chartHeight = height - padding * 2;
        const labels = data.labels || [];
        const datasets = data.datasets || [];
        const colors = ['#714B67', '#28a745', '#17a2b8', '#ffc107', '#dc3545', '#6f42c1'];

        if (labels.length === 0 || datasets.length === 0) {
            ctx.fillStyle = '#999';
            ctx.font = '14px Arial';
            ctx.textAlign = 'center';
            ctx.fillText('No data available', width/2, height/2);
            return;
        }

        ctx.strokeStyle = '#ccc';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(padding, padding);
        ctx.lineTo(padding, height - padding);
        ctx.lineTo(width - padding, height - padding);
        ctx.stroke();

        let maxValue = 1;
        datasets.forEach(d => {
            d.data.forEach(v => { if (v > maxValue) maxValue = v; });
        });
        maxValue = maxValue * 1.2;

        ctx.strokeStyle = '#f0f0f0';
        ctx.lineWidth = 0.5;
        const steps = 5;
        for (let i = 0; i <= steps; i++) {
            const y = padding + chartHeight - (i / steps) * chartHeight;
            ctx.beginPath();
            ctx.moveTo(padding, y);
            ctx.lineTo(width - padding, y);
            ctx.stroke();
            ctx.fillStyle = '#999';
            ctx.font = '10px Arial';
            ctx.textAlign = 'right';
            ctx.fillText(Math.round((i / steps) * maxValue), padding - 5, y + 3);
        }

        const groupWidth = chartWidth / labels.length;
        const barWidth = (groupWidth * 0.7) / datasets.length;
        const barSpacing = (groupWidth * 0.3) / datasets.length;

        datasets.forEach((dataset, di) => {
            const color = colors[di % colors.length];
            dataset.data.forEach((value, i) => {
                const x = padding + i * groupWidth + barSpacing + di * barWidth;
                const barHeight = (value / maxValue) * chartHeight;
                const y = height - padding - barHeight;

                if (barHeight > 0) {
                    ctx.fillStyle = color;
                    ctx.fillRect(x, y, barWidth, barHeight);
                    ctx.fillStyle = '#333';
                    ctx.font = '10px Arial';
                    ctx.textAlign = 'center';
                    ctx.fillText(value, x + barWidth/2, y - 5);
                }
            });
        });

        ctx.fillStyle = '#666';
        ctx.font = '11px Arial';
        ctx.textAlign = 'center';
        labels.forEach((label, i) => {
            const x = padding + i * groupWidth + groupWidth / 2;
            const displayLabel = label.length > 12 ? label.substring(0, 12) + '...' : label;
            ctx.fillText(displayLabel, x, height - padding + 20);
        });
    }

    drawPieChart(ctx, data, width, height) {
        const centerX = width / 2;
        const centerY = height / 2 - 10;
        const radius = Math.min(width, height) / 2 - 40;
        const colors = ['#6c757d', '#ffc107', '#28a745', '#dc3545', '#17a2b8', '#6f42c1'];

        const labels = data.labels || [];
        const values = data.datasets?.[0]?.data || [];

        if (values.length === 0 || values.reduce((a,b) => a+b, 0) === 0) {
            ctx.fillStyle = '#999';
            ctx.font = '14px Arial';
            ctx.textAlign = 'center';
            ctx.fillText('No data available', centerX, centerY);
            return;
        }

        const total = values.reduce((a, b) => a + b, 0);
        let startAngle = -Math.PI / 2;

        values.forEach((value, i) => {
            if (value === 0) return;
            const sliceAngle = (value / total) * 2 * Math.PI;
            const endAngle = startAngle + sliceAngle;
            const color = colors[i % colors.length];

            ctx.beginPath();
            ctx.moveTo(centerX, centerY);
            ctx.arc(centerX, centerY, radius, startAngle, endAngle);
            ctx.closePath();
            ctx.fillStyle = color;
            ctx.fill();

            if (value / total > 0.05) {
                const midAngle = startAngle + sliceAngle / 2;
                const labelRadius = radius * 0.65;
                const x = centerX + Math.cos(midAngle) * labelRadius;
                const y = centerY + Math.sin(midAngle) * labelRadius;
                ctx.fillStyle = '#fff';
                ctx.font = 'bold 11px Arial';
                ctx.textAlign = 'center';
                ctx.textBaseline = 'middle';
                ctx.fillText(Math.round(value / total * 100) + '%', x, y);
            }
            startAngle = endAngle;
        });

        const legendX = width - 120;
        let legendY = 20;
        const maxLegend = Math.min(labels.length, 8);
        for (let i = 0; i < maxLegend; i++) {
            const color = colors[i % colors.length];
            const label = labels[i] || 'Unknown';
            ctx.fillStyle = color;
            ctx.fillRect(legendX, legendY, 12, 12);
            ctx.fillStyle = '#333';
            ctx.font = '10px Arial';
            ctx.textAlign = 'left';
            const displayLabel = label.length > 15 ? label.substring(0, 15) + '...' : label;
            ctx.fillText(displayLabel, legendX + 17, legendY + 10);
            legendY += 18;
        }
    }

    drawDoughnutChart(ctx, data, width, height) {
        const centerX = width / 2;
        const centerY = height / 2 - 10;
        const outerRadius = Math.min(width, height) / 2 - 40;
        const innerRadius = outerRadius * 0.5;
        const colors = ['#28a745', '#ffc107', '#dc3545', '#6c757d', '#17a2b8', '#6f42c1'];

        const labels = data.labels || [];
        const values = data.datasets?.[0]?.data || [];

        if (values.length === 0 || values.reduce((a,b) => a+b, 0) === 0) {
            ctx.fillStyle = '#999';
            ctx.font = '14px Arial';
            ctx.textAlign = 'center';
            ctx.fillText('No data available', centerX, centerY);
            return;
        }

        const total = values.reduce((a, b) => a + b, 0);
        let startAngle = -Math.PI / 2;

        values.forEach((value, i) => {
            if (value === 0) return;
            const sliceAngle = (value / total) * 2 * Math.PI;
            const endAngle = startAngle + sliceAngle;
            const color = colors[i % colors.length];

            ctx.beginPath();
            ctx.arc(centerX, centerY, outerRadius, startAngle, endAngle);
            ctx.arc(centerX, centerY, innerRadius, endAngle, startAngle, true);
            ctx.closePath();
            ctx.fillStyle = color;
            ctx.fill();
            startAngle = endAngle;
        });

        ctx.fillStyle = '#333';
        ctx.font = 'bold 14px Arial';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText('Total: ' + total, centerX, centerY);
    }

    drawLineChart(ctx, data, width, height) {
        const padding = 40;
        const chartWidth = width - padding * 2;
        const chartHeight = height - padding * 2;
        const labels = data.labels || [];
        const datasets = data.datasets || [];
        const colors = ['#714B67', '#28a745', '#17a2b8', '#ffc107', '#dc3545', '#6f42c1'];

        if (labels.length === 0 || datasets.length === 0) {
            ctx.fillStyle = '#999';
            ctx.font = '14px Arial';
            ctx.textAlign = 'center';
            ctx.fillText('No data available', width/2, height/2);
            return;
        }

        let maxValue = 1;
        datasets.forEach(d => {
            d.data.forEach(v => { if (v > maxValue) maxValue = v; });
        });
        maxValue = maxValue * 1.2;

        ctx.strokeStyle = '#f0f0f0';
        ctx.lineWidth = 0.5;
        const steps = 5;
        for (let i = 0; i <= steps; i++) {
            const y = padding + chartHeight - (i / steps) * chartHeight;
            ctx.beginPath();
            ctx.moveTo(padding, y);
            ctx.lineTo(width - padding, y);
            ctx.stroke();
            ctx.fillStyle = '#999';
            ctx.font = '10px Arial';
            ctx.textAlign = 'right';
            ctx.fillText(Math.round((i / steps) * maxValue), padding - 5, y + 3);
        }

        const spacing = chartWidth / (labels.length - 1);

        datasets.forEach((dataset, di) => {
            const color = colors[di % colors.length];
            ctx.strokeStyle = color;
            ctx.lineWidth = 2;
            ctx.beginPath();

            dataset.data.forEach((value, i) => {
                const x = padding + i * spacing;
                const y = height - padding - (value / maxValue) * chartHeight;
                if (i === 0) ctx.moveTo(x, y);
                else ctx.lineTo(x, y);
            });
            ctx.stroke();

            dataset.data.forEach((value, i) => {
                const x = padding + i * spacing;
                const y = height - padding - (value / maxValue) * chartHeight;
                ctx.beginPath();
                ctx.arc(x, y, 4, 0, 2 * Math.PI);
                ctx.fillStyle = color;
                ctx.fill();
                ctx.fillStyle = '#333';
                ctx.font = '10px Arial';
                ctx.textAlign = 'center';
                ctx.fillText(value, x, y - 10);
            });

            if (dataset.label) {
                ctx.fillStyle = color;
                ctx.font = '12px Arial';
                ctx.textAlign = 'left';
                ctx.fillText(dataset.label, width - 100, padding + 20 + di * 20);
            }
        });

        ctx.fillStyle = '#666';
        ctx.font = '11px Arial';
        ctx.textAlign = 'center';
        labels.forEach((label, i) => {
            const x = padding + i * spacing;
            const displayLabel = label.length > 12 ? label.substring(0, 12) + '...' : label;
            ctx.fillText(displayLabel, x, height - padding + 20);
        });
    }
}

// ================================================================
// DUE DILIGENCE DASHBOARD
// ================================================================

export class DueDiligenceDashboard extends Component {
    static template = "due_diligence.Dashboard";
    static props = {
        ...standardWidgetProps,
    };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        
        this.state = useState({
            loading: true,
            filterType: 'all',
            dateFrom: '',
            dateTo: '',
            searchQuery: '',
            total_partners: 0,
            not_started_count: 0,
            in_progress_count: 0,
            completed_count: 0,
            rejected_count: 0,
            completion_rate: 0,
            total_documents: 0,
            verified_documents: 0,
            pending_documents: 0,
            rejected_documents: 0,
            expired_documents: 0,
            verification_rate: 0,
            recent_activities: [],
            // Chart data yang lebih informatif
            partner_status_chart: { labels: [], datasets: [] },
            document_status_chart: { labels: [], datasets: [] },
            document_trend_chart: { labels: [], datasets: [] },
            expiry_status_chart: { labels: [], datasets: [] },
            all_partners: [],
            all_documents: [],
        });

        this.loadData();
    }

    async loadData() {
        try {
            const partners = await this.orm.searchRead(
                'res.partner',
                [['active', '=', true], ['parent_id', '=', false]],
                ['name', 'due_diligence_status', 'due_diligence_completed', 
                 'due_diligence_date', 'due_diligence_user_id']
            );

            const documents = await this.orm.searchRead(
                'due.diligence.document',
                [],
                ['partner_id', 'name', 'state', 'verified', 'verified_date', 
                 'verified_user_id', 'create_date', 'expiry_date', 'is_required']
            );

            this.state.all_partners = partners;
            this.state.all_documents = documents;

            this.applyFilters();
            this.state.loading = false;
            setTimeout(() => this.renderCharts(), 300);

        } catch (error) {
            console.error('Error loading data:', error);
            this.notification.add(_t('Failed to load dashboard data'), { type: 'danger' });
            this.state.loading = false;
        }
    }

    applyFilters() {
        let partners = this.state.all_partners;
        let documents = this.state.all_documents;

        // Date filters
        if (this.state.dateFrom || this.state.dateTo) {
            const fromDate = this.state.dateFrom ? new Date(this.state.dateFrom) : null;
            const toDate = this.state.dateTo ? new Date(this.state.dateTo) : null;
            if (toDate) toDate.setHours(23, 59, 59);

            partners = partners.filter(p => {
                let date = p.due_diligence_date;
                if (!date) return false;
                const d = new Date(date);
                if (fromDate && d < fromDate) return false;
                if (toDate && d > toDate) return false;
                return true;
            });

            documents = documents.filter(d => {
                let date = null;
                switch (this.state.filterType) {
                    case 'document_created': date = d.create_date; break;
                    case 'document_verified': date = d.verified_date; break;
                    case 'expired': date = d.expiry_date; break;
                    default: date = d.create_date;
                }
                if (!date) return false;
                const dDate = new Date(date);
                if (fromDate && dDate < fromDate) return false;
                if (toDate && dDate > toDate) return false;
                return true;
            });
        }

        // Search filter
        if (this.state.searchQuery.trim()) {
            const query = this.state.searchQuery.toLowerCase().trim();
            partners = partners.filter(p => (p.name || '').toLowerCase().includes(query));
            const partnerIds = partners.map(p => p.id);
            documents = documents.filter(d => partnerIds.includes(d.partner_id?.[0]));
        }

        // --- STATISTICS ---
        const totalPartners = partners.length;
        const notStarted = partners.filter(p => p.due_diligence_status === 'not_started').length;
        const inProgress = partners.filter(p => p.due_diligence_status === 'in_progress').length;
        const completed = partners.filter(p => p.due_diligence_status === 'completed').length;
        const rejected = partners.filter(p => p.due_diligence_status === 'rejected').length;
        const completionRate = totalPartners > 0 ? (completed / totalPartners) * 100 : 0;

        const totalDocs = documents.length;
        const verified = documents.filter(d => d.verified === true).length;
        const pending = documents.filter(d => d.state === 'submitted').length;
        const rejectedDocs = documents.filter(d => d.state === 'rejected').length;
        const stateExpired = documents.filter(d => d.state === 'expired').length;
        const draft = documents.filter(d => d.state === 'draft').length;
        const verificationRate = totalDocs > 0 ? (verified / totalDocs) * 100 : 0;

        // ============================================================
        // ✅ PERBAIKAN: Hitung expired berdasarkan expiry_date
        // ============================================================
        const today = new Date();
        today.setHours(0, 0, 0, 0);
        
        // Dokumen yang sudah melewati expiry_date (apapun statusnya)
        const expiredByDate = documents.filter(d => {
            if (!d.expiry_date) return false;
            const expiryDate = new Date(d.expiry_date);
            expiryDate.setHours(0, 0, 0, 0);
            return expiryDate < today;
        }).length;

        // Dokumen yang akan kadaluarsa dalam 30 hari
        const expiringSoon = documents.filter(d => {
            if (!d.expiry_date) return false;
            const expiryDate = new Date(d.expiry_date);
            expiryDate.setHours(0, 0, 0, 0);
            const diffDays = Math.ceil((expiryDate - today) / (1000 * 60 * 60 * 24));
            return diffDays > 0 && diffDays <= 30 && d.verified;
        }).length;

        // Dokumen yang masih valid (belum expired)
        const validDocs = documents.filter(d => {
            if (!d.expiry_date) return false;
            const expiryDate = new Date(d.expiry_date);
            expiryDate.setHours(0, 0, 0, 0);
            return expiryDate >= today && d.verified;
        }).length;

        const noExpiry = documents.filter(d => !d.expiry_date).length;

        // --- CHART 4: Expiry Status ---
        const expiryStatusChart = {
            labels: ['Valid (Not Expired)', 'Expiring Soon (≤30 days)', 'Expired', 'No Expiry Date'],
            datasets: [{
                data: [validDocs, expiringSoon, expiredByDate, noExpiry],
                backgroundColor: ['#28a745', '#ffc107', '#dc3545', '#6c757d']
            }]
        };

        // --- RECENT ACTIVITIES ---
        const sortedDocs = [...documents].sort((a, b) => {
            return new Date(b.create_date || 0) - new Date(a.create_date || 0);
        });

        const recentActivities = sortedDocs.slice(0, 10).map(d => {
            const partner = partners.find(p => p.id === d.partner_id?.[0]);
            const verifiedUser = d.verified_user_id ? d.verified_user_id[1] : '-';
            return {
                partner_name: partner ? partner.name : '-',
                document_name: d.name || '-',
                state: d.state || 'draft',
                date: d.create_date ? new Date(d.create_date).toLocaleDateString('en-US') : '-',
                verified_by: d.verified ? verifiedUser : '-',
                expiry_date: d.expiry_date ? new Date(d.expiry_date).toLocaleDateString('en-US') : '-',
                is_required: d.is_required ? 'Required' : 'Optional',
                is_expired: d.expiry_date ? new Date(d.expiry_date) < today : false,
            };
        });

        // --- CHART 1: Partner Due Diligence Status ---
        const partnerStatusChart = {
            labels: ['Not Started', 'In Progress', 'Completed', 'Rejected'],
            datasets: [{
                data: [notStarted, inProgress, completed, rejected],
                backgroundColor: ['#6c757d', '#ffc107', '#28a745', '#dc3545']
            }]
        };

        // --- CHART 2: Document Status ---
        const documentStatusChart = {
            labels: ['Verified', 'Pending', 'Rejected', 'Expired (state)', 'Draft'],
            datasets: [{
                data: [verified, pending, rejectedDocs, stateExpired, draft],
                backgroundColor: ['#28a745', '#ffc107', '#dc3545', '#6c757d', '#17a2b8']
            }]
        };

        // --- CHART 3: Document Trend per Month ---
        const monthMap = {};
        documents.forEach(d => {
            if (d.create_date) {
                const date = new Date(d.create_date);
                const key = date.getFullYear() + '-' + String(date.getMonth() + 1).padStart(2, '0');
                const label = date.toLocaleDateString('en-US', { month: 'short', year: 'numeric' });
                if (!monthMap[key]) monthMap[key] = { label, total: 0, verified: 0, rejected: 0, pending: 0 };
                monthMap[key].total += 1;
                if (d.verified) monthMap[key].verified += 1;
                else if (d.state === 'rejected') monthMap[key].rejected += 1;
                else if (d.state === 'submitted') monthMap[key].pending += 1;
            }
        });
        const sortedMonths = Object.keys(monthMap).sort();
        const documentTrendChart = {
            labels: sortedMonths.map(k => monthMap[k].label),
            datasets: [
                { label: 'Total', data: sortedMonths.map(k => monthMap[k].total || 0) },
                { label: 'Verified', data: sortedMonths.map(k => monthMap[k].verified || 0) },
                { label: 'Rejected', data: sortedMonths.map(k => monthMap[k].rejected || 0) },
                { label: 'Pending', data: sortedMonths.map(k => monthMap[k].pending || 0) }
            ]
        };

        // --- UPDATE STATE ---
        this.state.total_partners = totalPartners;
        this.state.not_started_count = notStarted;
        this.state.in_progress_count = inProgress;
        this.state.completed_count = completed;
        this.state.rejected_count = rejected;
        this.state.completion_rate = Number(completionRate).toFixed(2);
        this.state.total_documents = totalDocs;
        this.state.verified_documents = verified;
        this.state.pending_documents = pending;
        this.state.rejected_documents = rejectedDocs;
        this.state.expired_documents = expiredByDate; // ✅ Perbaikan: berdasarkan expiry_date
        this.state.expired_by_date = expiredByDate;
        this.state.verification_rate = Number(verificationRate).toFixed(2);
        this.state.recent_activities = recentActivities;
        this.state.partner_status_chart = partnerStatusChart;
        this.state.document_status_chart = documentStatusChart;
        this.state.document_trend_chart = documentTrendChart;
        this.state.expiry_status_chart = expiryStatusChart;
    }

    renderCharts() {
        const chartConfigs = [
            { id: 'partner_status_chart', data: this.state.partner_status_chart, type: 'pie' },
            { id: 'document_status_chart', data: this.state.document_status_chart, type: 'doughnut' },
            { id: 'document_trend_chart', data: this.state.document_trend_chart, type: 'bar' },
            { id: 'expiry_status_chart', data: this.state.expiry_status_chart, type: 'pie' },
        ];

        chartConfigs.forEach(({ id, data, type }) => {
            const canvas = document.getElementById(id);
            if (canvas && data.labels && data.labels.length > 0) {
                try {
                    new SimpleChart(canvas, { type, data });
                } catch (e) {
                    console.warn('Error rendering chart:', id, e);
                }
            }
        });
    }

    onFilterTypeChange(event) {
        this.state.filterType = event.target.value;
        this.applyFilters();
        setTimeout(() => this.renderCharts(), 300);
    }

    onDateChange() {
        this.applyFilters();
        setTimeout(() => this.renderCharts(), 300);
    }

    onSearch(event) {
        this.state.searchQuery = event.target.value;
        this.applyFilters();
        setTimeout(() => this.renderCharts(), 300);
    }

    async refreshData() {
        this.state.loading = true;
        await this.loadData();
        this.notification.add(_t('Data refreshed'), { type: 'success' });
    }

    openPartners() {
        this.action.doAction('base.action_partner_form');
    }

    openDocuments() {
        this.action.doAction('due_diligence.action_due_diligence_document');
    }
}

export const dueDiligenceDashboard = {
    component: DueDiligenceDashboard,
};

registry.category("view_widgets").add("due_diligence_dashboard", dueDiligenceDashboard);