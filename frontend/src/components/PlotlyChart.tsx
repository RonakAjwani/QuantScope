'use client';

import dynamic from 'next/dynamic';

const Plot = dynamic(() => import('react-plotly.js'), { ssr: false });

interface PlotlyChartProps {
  data: Plotly.Data[];
  layout?: Partial<Plotly.Layout>;
  style?: React.CSSProperties;
  title?: string;
}

const BASE_LAYOUT: Partial<Plotly.Layout> = {
  paper_bgcolor: 'transparent',
  plot_bgcolor: 'transparent',
  font: { family: "'JetBrains Mono', monospace", size: 11, color: '#888888' },
  margin: { l: 50, r: 20, t: 10, b: 40 },
  xaxis: {
    gridcolor: 'rgba(0,0,0,0.05)',
    linecolor: '#d1d5db',
    zeroline: false,
  },
  yaxis: {
    gridcolor: 'rgba(0,0,0,0.05)',
    linecolor: '#d1d5db',
    zeroline: false,
  },
  showlegend: false,
  autosize: true,
};

export default function PlotlyChart({ data, layout, style, title }: PlotlyChartProps) {
  const mergedLayout = { ...BASE_LAYOUT, ...layout };

  return (
    <div className="chart-container">
      {title && (
        <div className="chart-header">
          <div className="title-md">{title}</div>
        </div>
      )}
      <Plot
        data={data}
        layout={mergedLayout}
        config={{ responsive: true, displayModeBar: false }}
        style={{ width: '100%', height: '300px', ...style }}
        useResizeHandler
      />
    </div>
  );
}
