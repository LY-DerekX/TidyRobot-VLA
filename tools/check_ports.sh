#!/bin/bash

echo "======================================================================"
echo "  检查XLerobot串口设备"
echo "======================================================================"

echo -e "\n[1] 当前ttyACM设备："
ls -l /dev/ttyACM* 2>/dev/null || echo "  未找到ttyACM设备"

echo -e "\n[2] 稳定串口ID映射："
ls -l /dev/serial/by-id/ 2>/dev/null | grep -i usb || echo "  未找到串口设备"

echo -e "\n[3] 预期配置："
echo "  左臂 (Leader):   /dev/ttyACM0 <- usb-1a86_USB_Single_Serial_5AE6079870-if00"
echo "  右臂 (Follower): /dev/ttyACM1 <- usb-1a86_USB_Single_Serial_5AE6057693-if00"

echo -e "\n======================================================================"
echo "  检查完成"
echo "======================================================================"
