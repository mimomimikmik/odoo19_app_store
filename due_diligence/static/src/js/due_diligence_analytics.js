/** @odoo-module **/

import { Component, useState, onMounted, onWillUnmount } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class DueDiligenceAnalytics extends Component {
    static template = "due_diligence.Analytics";
    
    setup() {
        this.orm = useService("orm");
        this.chart = null;
        this.chartCanvas = null;
        
        this.state = useState({
            loading: false,
            chartData: null,
        });
        
        onMounted(() => {
            this.renderChart();
        });
        
        onWillUnmount(() => {
            if (this.chart) {
                this.chart.destroy();
            }
        });
    }
    
    async renderChart() {
        const canvas = document.getElementById('analytics_chart');
        if (!canvas) return;
        
        this.chartCanvas = canvas;
        const ctx = canvas.getContext('2d');
        
        // Get chart data from model
        const data = await this.orm.call(
            'due.diligence.analytics',
            '_get_chart_data',
            []
        );
        
        if (data && data.labels && data.labels.length > 0) {
            // Simple chart drawing (replace with actual Chart.js or custom)
            this.drawSimpleChart(ctx, data);
        }
    }
    
    drawSimpleChart(ctx, data) {
        const rect = this.chartCanvas.parentElement.getBoundingClientRect();
        const width = rect.width || 600;
        const height = 300;
        
        this.chartCanvas.width = width;
        this.chartCanvas.height = height;
        ctx.clearRect(0, 0, width, height);
        
        // Draw placeholder
        ctx.fillStyle = '#6c757d';
        ctx.font = '16px Arial';
        ctx.textAlign = 'center';
        ctx.fillText('📊 Analytics Chart', width/2, height/2 - 10);
        ctx.font = '12px Arial';
        ctx.fillText('Data: ' + data.labels.join(', '), width/2, height/2 + 20);
    }
}

export const dueDiligenceAnalyticsWidget = {
    component: DueDiligenceAnalytics,
};

registry.category("view_widgets").add("due_diligence_analytics", dueDiligenceAnalyticsWidget);