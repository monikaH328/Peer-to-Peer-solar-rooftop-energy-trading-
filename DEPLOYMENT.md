# Deployment Guide

This guide covers deployment and containerization of the P2P Solar Energy Trading System with AI Integration.

## Overview

The system supports multiple deployment environments with Docker containerization:

- **Development**: Local development with hot reloading and debugging tools
- **Testing**: Automated testing environment with mock services
- **Staging**: Pre-production environment with real services
- **Production**: Optimized production deployment

## Quick Start

### 1. Prerequisites

- Docker and Docker Compose
- Python 3.11+
- Git

### 2. Initial Setup

```bash
# Clone and setup
git clone <repository>
cd p2p-solar-trading

# Setup environment (interactive)
./scripts/setup-environment.sh development

# Or setup manually
cp config/.env.template .env
# Edit .env with your API keys
```

### 3. Deploy

```bash
# Development
./scripts/deploy.sh -e development deploy

# Production
./scripts/deploy.sh -e production deploy
```

### 4. Verify

```bash
# Check status
./scripts/deploy.sh status

# Health check
python scripts/health-check.py

# View logs
./scripts/deploy.sh logs
```

## Detailed Setup

### Environment Setup

Use the setup script for automated environment preparation:

```bash
# Development environment
./scripts/setup-environment.sh development

# Production environment (requires confirmation)
./scripts/setup-environment.sh production --force
```

The setup script will:
- Check system requirements
- Create necessary directories
- Setup configuration files
- Configure mock services (dev/test)
- Setup monitoring (staging/prod)
- Install Python dependencies
- Validate the setup

### Manual Configuration

#### 1. Environment Variables

Create `.env` file from template:

```bash
cp config/.env.template .env
```

Edit with your values:

```bash
# Required API keys
CREWAI_API_KEY=your_openai_api_key
WEATHER_API_KEY=your_weather_api_key
GOOGLE_MAPS_API_KEY=your_google_maps_api_key

# Environment settings
ENVIRONMENT=production
LOG_LEVEL=INFO
DEBUG_MODE=false
```

#### 2. Configuration Files

Choose or customize configuration:

```bash
# Use existing configuration
ls config/*.json

# Or create custom configuration
python config/setup_config.py
```

#### 3. Validate Configuration

```bash
python config/validate_config.py
```

## Deployment Commands

### Basic Operations

```bash
# Deploy to environment
./scripts/deploy.sh -e <environment> deploy

# Start services
./scripts/deploy.sh start

# Stop services
./scripts/deploy.sh stop

# Restart services
./scripts/deploy.sh restart

# Check status
./scripts/deploy.sh status

# View logs
./scripts/deploy.sh logs [service_name]
```

### Advanced Operations

```bash
# Deploy without building images
./scripts/deploy.sh --no-build deploy

# Force deployment without confirmation
./scripts/deploy.sh --force deploy

# Use custom compose file
./scripts/deploy.sh -f docker-compose.custom.yml deploy

# Cleanup containers and volumes
./scripts/deploy.sh cleanup --force
```

### Backup and Restore

```bash
# Create backup
./scripts/deploy.sh backup

# Restore from backup
./scripts/deploy.sh restore backups/20231201_120000.tar.gz
```

## Environment-Specific Deployments

### Development Environment

**Purpose**: Local development with debugging capabilities

**Features**:
- Hot code reloading
- Debug logging
- Mock external services
- Jupyter notebook access
- Development tools

**Deployment**:
```bash
# Setup
./scripts/setup-environment.sh development

# Deploy
./scripts/deploy.sh -e development deploy

# Access services
# - Trading System: http://localhost:8000
# - Mock Services: http://localhost:8081
# - Jupyter: http://localhost:8888
```

**Docker Compose**: `docker-compose.dev.yml`

### Testing Environment

**Purpose**: Automated testing and CI/CD

**Features**:
- Fast startup/shutdown
- Mock external services
- Test data isolation
- Coverage reporting

**Deployment**:
```bash
# Setup
./scripts/setup-environment.sh testing

# Deploy
./scripts/deploy.sh -e testing deploy

# Run tests
docker-compose -f docker-compose.test.yml run --rm trading-system-test
```

**Docker Compose**: `docker-compose.test.yml`

### Staging Environment

**Purpose**: Pre-production testing with real services

**Features**:
- Production-like configuration
- Real external API integration
- Performance monitoring
- Load testing capabilities

**Deployment**:
```bash
# Setup
./scripts/setup-environment.sh staging

# Deploy
./scripts/deploy.sh -e staging deploy

# Monitor
# - Grafana: http://localhost:3000
# - Prometheus: http://localhost:9090
```

**Docker Compose**: `docker-compose.yml`

### Production Environment

**Purpose**: Live production deployment

**Features**:
- Optimized performance
- High availability
- Comprehensive monitoring
- Security hardening
- Backup automation

**Deployment**:
```bash
# Setup (requires confirmation)
./scripts/setup-environment.sh production

# Deploy
./scripts/deploy.sh -e production deploy

# Monitor health
python scripts/health-check.py -e production
```

**Docker Compose**: `docker-compose.yml`

## Container Architecture

### Multi-Stage Dockerfile

The system uses a multi-stage Dockerfile for optimization:

1. **Base**: Common Python environment
2. **Dependencies**: Install Python packages
3. **Development**: Add development tools
4. **Production**: Optimized production image
5. **Testing**: Testing-specific setup

### Services

#### Core Services

- **trading-system**: Main application
- **redis**: Caching and session storage
- **postgres**: Persistent data storage

#### Monitoring (Staging/Production)

- **prometheus**: Metrics collection
- **grafana**: Visualization dashboard
- **nginx**: Reverse proxy and load balancer

#### Development Tools

- **mock-services**: Mock external APIs
- **jupyter**: Development notebooks

### Networking

All services communicate through Docker networks:
- `trading-network`: Production network
- `trading-dev-network`: Development network
- `trading-test-network`: Testing network

### Volumes

Persistent data storage:
- `redis-data`: Redis persistence
- `postgres-data`: Database storage
- `prometheus-data`: Metrics storage
- `grafana-data`: Dashboard configuration

## Health Monitoring

### Health Checks

Built-in health checks for all services:

```bash
# System health check
python scripts/health-check.py

# Specific environment
python scripts/health-check.py -e production

# JSON output
python scripts/health-check.py -f json
```

### Monitoring Stack

**Prometheus** collects metrics from:
- Trading system application
- Redis performance
- PostgreSQL statistics
- System resources

**Grafana** provides dashboards for:
- Application performance
- AI agent activities
- Trading metrics
- System health

Access monitoring:
- Grafana: http://localhost:3000 (admin/admin)
- Prometheus: http://localhost:9090

### Log Management

Centralized logging with structured output:

```bash
# View all logs
./scripts/deploy.sh logs

# Specific service logs
./scripts/deploy.sh logs trading-system

# Follow logs
./scripts/deploy.sh logs -f trading-system
```

Log locations:
- Container logs: Docker logging driver
- Application logs: `/app/logs/` (mounted volume)
- System logs: Host system journal

## Security Considerations

### Production Security

1. **Environment Variables**: Store sensitive data in `.env`
2. **API Keys**: Use environment-specific keys
3. **Network Security**: Configure firewall rules
4. **SSL/TLS**: Enable HTTPS in production
5. **Access Control**: Implement authentication

### Container Security

1. **Non-root User**: Containers run as `trading` user
2. **Read-only Filesystems**: Where possible
3. **Resource Limits**: CPU and memory constraints
4. **Security Scanning**: Regular image scanning

### Data Security

1. **Encryption**: Encrypt sensitive data at rest
2. **Backup Encryption**: Secure backup storage
3. **Access Logs**: Audit trail for data access
4. **Data Retention**: Implement retention policies

## Performance Optimization

### Resource Allocation

Configure resources based on environment:

```yaml
# docker-compose.yml
services:
  trading-system:
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 4G
        reservations:
          cpus: '1.0'
          memory: 2G
```

### Caching Strategy

Multi-level caching:
1. **Redis**: Application-level caching
2. **HTTP Cache**: API response caching
3. **Database**: Query result caching

### Database Optimization

1. **Connection Pooling**: Efficient database connections
2. **Indexing**: Optimize query performance
3. **Partitioning**: Large table management
4. **Backup Strategy**: Regular automated backups

## Troubleshooting

### Common Issues

#### 1. Container Won't Start

```bash
# Check logs
./scripts/deploy.sh logs trading-system

# Check configuration
python config/validate_config.py

# Check resources
docker system df
```

#### 2. API Connection Errors

```bash
# Check network connectivity
docker network ls
docker network inspect trading-network

# Test API endpoints
curl http://localhost:8000/health
```

#### 3. Database Connection Issues

```bash
# Check database status
./scripts/deploy.sh logs postgres

# Test connection
docker exec p2p-postgres pg_isready -U trading_user
```

#### 4. Performance Issues

```bash
# Check resource usage
docker stats

# Check system resources
python scripts/health-check.py

# Review configuration
python config/validate_config.py
```

### Debug Mode

Enable debug mode for troubleshooting:

```bash
# Set debug environment
export DEBUG_MODE=true
export LOG_LEVEL=DEBUG

# Redeploy with debug settings
./scripts/deploy.sh restart
```

### Log Analysis

Analyze logs for issues:

```bash
# Search for errors
./scripts/deploy.sh logs | grep ERROR

# Check specific timeframe
./scripts/deploy.sh logs --since="1h" trading-system

# Export logs for analysis
./scripts/deploy.sh logs > system_logs.txt
```

## Maintenance

### Regular Maintenance Tasks

1. **Update Dependencies**: Regular security updates
2. **Backup Verification**: Test backup restoration
3. **Performance Review**: Monitor and optimize
4. **Security Audit**: Regular security assessment

### Update Procedure

```bash
# 1. Backup current system
./scripts/deploy.sh backup

# 2. Update code
git pull origin main

# 3. Update dependencies
pip install -r requirements.txt

# 4. Rebuild and deploy
./scripts/deploy.sh --force deploy

# 5. Verify deployment
python scripts/health-check.py
```

### Scaling

#### Horizontal Scaling

```yaml
# docker-compose.yml
services:
  trading-system:
    deploy:
      replicas: 3
    ports:
      - "8000-8002:8000"
```

#### Load Balancing

Configure nginx for load balancing:

```nginx
upstream trading_backend {
    server trading-system-1:8000;
    server trading-system-2:8000;
    server trading-system-3:8000;
}
```

## CI/CD Integration

### GitHub Actions Example

```yaml
name: Deploy
on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Setup Environment
        run: ./scripts/setup-environment.sh production --force
        
      - name: Validate Configuration
        run: python config/validate_config.py
        
      - name: Deploy
        run: ./scripts/deploy.sh -e production deploy
        
      - name: Health Check
        run: python scripts/health-check.py -e production
```

### Deployment Pipeline

1. **Code Commit**: Trigger on main branch
2. **Testing**: Run automated tests
3. **Build**: Create Docker images
4. **Deploy**: Deploy to staging
5. **Validation**: Health checks and tests
6. **Production**: Deploy to production
7. **Monitoring**: Verify deployment success

## Support

### Getting Help

1. **Documentation**: Check this guide and README files
2. **Health Check**: Run system health diagnostics
3. **Logs**: Review application and system logs
4. **Configuration**: Validate configuration settings

### Reporting Issues

When reporting deployment issues, include:

1. Environment details (`python scripts/health-check.py -f json`)
2. Configuration validation output
3. Relevant log excerpts
4. Steps to reproduce the issue
5. Expected vs actual behavior

This deployment guide provides comprehensive coverage of all deployment scenarios and operational procedures for the P2P Solar Energy Trading System.