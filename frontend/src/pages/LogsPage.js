
import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import {
  Box,
  Container,
  Paper,
  Typography,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Button,
  Switch,
  FormControlLabel,
  CircularProgress,
  Alert,
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import PauseIcon from '@mui/icons-material/Pause';
import DeleteIcon from '@mui/icons-material/Delete';
import { API_CONFIG } from '../config/api';

const LogsPage = () => {
  const [logs, setLogs] = useState([]);
  const [source, setSource] = useState('backend');
  const [lines, setLines] = useState(100);
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const logsEndRef = useRef(null);
  const intervalRef = useRef(null);

  const scrollToBottom = () => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const fetchLogs = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await axios.get(
        `${API_CONFIG.ENDPOINTS.LOGS}?source=${source}&lines=${lines}`
      );

      if (response.data.status === 'success') {
        setLogs(response.data.logs);
        setTimeout(scrollToBottom, 100);
      } else {
        setError('Failed to fetch logs');
      }
    } catch (err) {
      setError(`Error fetching logs: ${err.response?.data?.detail || err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const clearLogs = async () => {
    if (!window.confirm(`Are you sure you want to clear ${source} logs?`)) {
      return;
    }
    try {
      await axios.delete(`${API_CONFIG.ENDPOINTS.LOGS}?source=${source}`);
      setLogs([]);
    } catch (err) {
      setError(`Error clearing logs: ${err.response?.data?.detail || err.message}`);
    }
  };

  useEffect(() => {
    fetchLogs();
  }, [source, lines]);

  useEffect(() => {
    if (autoRefresh) {
      intervalRef.current = setInterval(fetchLogs, 2000);
    } else {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
    }

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
    };
  }, [autoRefresh, source, lines]);

  const handleSourceChange = (event) => {
    setSource(event.target.value);
  };

  const handleLinesChange = (event) => {
    setLines(event.target.value);
  };

  const handleAutoRefreshToggle = () => {
    setAutoRefresh(!autoRefresh);
  };

  const getLogLineColor = (line) => {
    if (line.includes('ERROR') || line.includes('Error')) return '#ff6b6b';
    if (line.includes('WARNING') || line.includes('Warning')) return '#ffa500';
    if (line.includes('INFO') || line.includes('success')) return '#4caf50';
    if (line.includes('DEBUG')) return '#2196f3';
    return '#ffffff';
  };

  return (
    <Container maxWidth="xl" sx={{ py: 4 }}>
      <Box sx={{ mb: 3 }}>
        <Typography variant="h4" gutterBottom>
          Live Logs Viewer
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Monitor your application logs in real-time
        </Typography>
      </Box>

      <Paper sx={{ p: 3, mb: 3 }}>
        <Box sx={{ display: 'flex', gap: 2, flexWrap: 'wrap', alignItems: 'center' }}>
          <FormControl sx={{ minWidth: 200 }}>
            <InputLabel>Log Source</InputLabel>
            <Select value={source} onChange={handleSourceChange} label="Log Source">
              <MenuItem value="backend">Backend</MenuItem>
              <MenuItem value="frontend">Frontend</MenuItem>
              <MenuItem value="sqlite-browser">SQLite Browser</MenuItem>
            </Select>
          </FormControl>

          <FormControl sx={{ minWidth: 150 }}>
            <InputLabel>Lines</InputLabel>
            <Select value={lines} onChange={handleLinesChange} label="Lines">
              <MenuItem value={50}>50</MenuItem>
              <MenuItem value={100}>100</MenuItem>
              <MenuItem value={200}>200</MenuItem>
              <MenuItem value={500}>500</MenuItem>
              <MenuItem value={1000}>1000</MenuItem>
            </Select>
          </FormControl>

          <Button
            variant="contained"
            onClick={fetchLogs}
            disabled={loading || autoRefresh}
            startIcon={<RefreshIcon />}
          >
            Refresh
          </Button>

          <Button
            variant="outlined"
            color="error"
            onClick={clearLogs}
            disabled={loading || autoRefresh}
            startIcon={<DeleteIcon />}
          >
            Clear Logs
          </Button>

          <FormControlLabel
            control={
              <Switch
                checked={autoRefresh}
                onChange={handleAutoRefreshToggle}
                color="primary"
              />
            }
            label={
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                {autoRefresh ? <PauseIcon fontSize="small" /> : <PlayArrowIcon fontSize="small" />}
                Auto-refresh (2s)
              </Box>
            }
          />

          {loading && <CircularProgress size={24} />}
        </Box>
      </Paper>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      <Paper
        sx={{
          p: 2,
          backgroundColor: '#1e1e1e',
          minHeight: '500px',
          maxHeight: '700px',
          overflow: 'auto',
          fontFamily: 'monospace',
        }}
      >
        {logs.length === 0 ? (
          <Typography color="text.secondary" sx={{ textAlign: 'center', py: 4 }}>
            No logs available
          </Typography>
        ) : (
          logs.map((line, index) => (
            <Box
              key={index}
              sx={{
                py: 0.25,
                px: 1,
                fontSize: '0.85rem',
                color: getLogLineColor(line),
                whiteSpace: 'pre-wrap',
                wordBreak: 'break-all',
                '&:hover': {
                  backgroundColor: 'rgba(255, 255, 255, 0.05)',
                },
              }}
            >
              {line}
            </Box>
          ))
        )}
        <div ref={logsEndRef} />
      </Paper>

      <Box sx={{ mt: 2, textAlign: 'center' }}>
        <Typography variant="caption" color="text.secondary">
          Showing last {logs.length} lines from {source}
        </Typography>
      </Box>
    </Container>
  );
};

export default LogsPage;