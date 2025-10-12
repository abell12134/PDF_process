#!/bin/bash

# PDF表格提取程序后台运行脚本
# 使用方法: ./run_background.sh [start|stop|status|logs]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_SCRIPT="$SCRIPT_DIR/extract_target_tables.py"
PID_FILE="$SCRIPT_DIR/pdf_extraction.pid"
LOG_DIR="$SCRIPT_DIR/logs"

# 确保logs目录存在
mkdir -p "$LOG_DIR"

case "$1" in
    start)
        if [ -f "$PID_FILE" ] && kill -0 $(cat "$PID_FILE") 2>/dev/null; then
            echo "程序已经在运行中 (PID: $(cat $PID_FILE))"
            exit 1
        fi
        
        echo "启动PDF表格提取程序..."
        cd "$SCRIPT_DIR"
        
        # 使用nohup在后台运行，输出重定向到日志文件
        nohup python3 "$PYTHON_SCRIPT" > "$LOG_DIR/nohup.log" 2>&1 &
        
        # 保存进程ID
        echo $! > "$PID_FILE"
        
        echo "程序已启动，PID: $!"
        echo "日志文件位置: $LOG_DIR/"
        echo "使用 './run_background.sh logs' 查看实时日志"
        echo "使用 './run_background.sh stop' 停止程序"
        ;;
        
    stop)
        if [ ! -f "$PID_FILE" ]; then
            echo "程序未运行"
            exit 1
        fi
        
        PID=$(cat "$PID_FILE")
        if kill -0 "$PID" 2>/dev/null; then
            echo "正在停止程序 (PID: $PID)..."
            kill -TERM "$PID"
            
            # 等待程序优雅退出
            for i in {1..10}; do
                if ! kill -0 "$PID" 2>/dev/null; then
                    break
                fi
                sleep 1
            done
            
            # 如果还没退出，强制杀死
            if kill -0 "$PID" 2>/dev/null; then
                echo "强制停止程序..."
                kill -KILL "$PID"
            fi
            
            rm -f "$PID_FILE"
            echo "程序已停止"
        else
            echo "程序未运行，清理PID文件"
            rm -f "$PID_FILE"
        fi
        ;;
        
    status)
        if [ -f "$PID_FILE" ] && kill -0 $(cat "$PID_FILE") 2>/dev/null; then
            PID=$(cat "$PID_FILE")
            echo "程序正在运行 (PID: $PID)"
            
            # 显示进程信息
            ps -p "$PID" -o pid,ppid,cmd,etime,pcpu,pmem
            
            # 显示最新的日志文件
            LATEST_LOG=$(ls -t "$LOG_DIR"/pdf_extraction_*.log 2>/dev/null | head -1)
            if [ -n "$LATEST_LOG" ]; then
                echo "最新日志文件: $LATEST_LOG"
                echo "最后几行日志:"
                tail -5 "$LATEST_LOG"
            fi
        else
            echo "程序未运行"
            if [ -f "$PID_FILE" ]; then
                rm -f "$PID_FILE"
            fi
        fi
        ;;
        
    logs)
        # 显示实时日志
        LATEST_LOG=$(ls -t "$LOG_DIR"/pdf_extraction_*.log 2>/dev/null | head -1)
        if [ -n "$LATEST_LOG" ]; then
            echo "实时查看日志: $LATEST_LOG"
            echo "按 Ctrl+C 退出日志查看"
            tail -f "$LATEST_LOG"
        else
            echo "未找到日志文件"
            echo "可用的日志文件:"
            ls -la "$LOG_DIR"/ 2>/dev/null || echo "logs目录为空"
        fi
        ;;
        
    *)
        echo "使用方法: $0 {start|stop|status|logs}"
        echo ""
        echo "命令说明:"
        echo "  start  - 启动PDF表格提取程序"
        echo "  stop   - 停止运行中的程序"
        echo "  status - 查看程序运行状态"
        echo "  logs   - 实时查看程序日志"
        echo ""
        echo "示例:"
        echo "  $0 start    # 启动程序"
        echo "  $0 status   # 查看状态"
        echo "  $0 logs     # 查看日志"
        echo "  $0 stop     # 停止程序"
        exit 1
        ;;
esac