#!/bin/bash
# 테스트 스크립트

echo "Running tests..."
pytest tests/ -v --cov=src --cov-report=html --cov-report=term

echo "Test coverage report generated in htmlcov/index.html"
