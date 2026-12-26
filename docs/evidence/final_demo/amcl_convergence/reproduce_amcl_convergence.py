#!/usr/bin/env python3
"""Measure AMCL recovery against independent Gazebo ground truth."""
import argparse, csv, math, os, subprocess, time
from pathlib import Path
import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped, TwistStamped
from nav2_msgs.msg import ParticleCloud
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import LaserScan
from rclpy.qos import qos_profile_sensor_data
from gz.transport import Node as GzNode
from gz.msgs.pose_v_pb2 import Pose_V

p=argparse.ArgumentParser()
p.add_argument('--dx',type=float,default=1.15)
p.add_argument('--dy',type=float,default=.35)
p.add_argument('--dyaw',type=float,default=.3)
p.add_argument('--std',type=float,default=.55)
p.add_argument('--out',required=True)
args=p.parse_args()
out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
rclpy.init()
node=rclpy.create_node('amcl_recovery_measurement',parameter_overrides=[rclpy.parameter.Parameter('use_sim_time',value=True)])
clock=None; scan=None; est=None; cloud=None; truth=None; updates=0
def secs(t): return t.sec+getattr(t,'nanosec',getattr(t,'nsec',0))*1e-9
def yaw(q): return math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))
def on_clock(m):
    global clock
    clock=secs(m.clock)
def on_scan(m):
    global scan
    scan=m
def on_est(m):
    global est,updates
    est=m; updates+=1
def on_cloud(m):
    global cloud
    cloud=m
def on_truth(m):
    global truth
    for model in m.pose:
        if model.name=='derinbot':
            truth=(model.position.x+6.5,model.position.y,yaw(model.orientation),secs(m.header.stamp))
            break
node.create_subscription(Clock,'/clock',on_clock,qos_profile_sensor_data)
node.create_subscription(LaserScan,'/scan',on_scan,qos_profile_sensor_data)
node.create_subscription(PoseWithCovarianceStamped,'/amcl_pose',on_est,10)
node.create_subscription(ParticleCloud,'/particle_cloud',on_cloud,qos_profile_sensor_data)
gz=GzNode()
gz.subscribe(Pose_V,'/world/underground_city/dynamic_pose/info',on_truth)
vel=node.create_publisher(TwistStamped,'/cmd_vel',10)
init=node.create_publisher(PoseWithCovarianceStamped,'/initialpose',10)
def spin(): rclpy.spin_once(node,timeout_sec=.03)
def drive(v=0.,w=0.):
    m=TwistStamped(); m.header.stamp=node.get_clock().now().to_msg(); m.header.frame_id='base_footprint'
    if v>0 and scan:
        front=[d for i,d in enumerate(scan.ranges) if abs(scan.angle_min+i*scan.angle_increment)<.40 and math.isfinite(d)]
        if front and min(front)<.52: v=0.
    m.twist.linear.x=v; m.twist.angular.z=w; vel.publish(m)
def error():
    a=est.pose.pose.position
    return math.hypot(a.x-truth[0],a.y-truth[1])
def wait_ready():
    t=time.monotonic()
    while not (clock is not None and truth and scan and est and cloud and init.get_subscription_count()):
        if time.monotonic()-t>90: raise RuntimeError('readiness timeout')
        spin()
def shot(name):
    subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','x11grab','-video_size','1600x900','-i',os.environ['DISPLAY'],'-frames:v','1',str(out/(name+'.png'))],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def record(phase):
    if not (est and truth and cloud): return
    a=est.pose.pose
    c=est.pose.covariance
    tx,ty,ta,tt=truth
    ang=math.atan2(math.sin(yaw(a.orientation)-ta),math.cos(yaw(a.orientation)-ta))
    row=[phase,round(clock-t0,3),clock,tt,secs(est.header.stamp),tx,ty,ta,a.position.x,a.position.y,yaw(a.orientation),math.hypot(a.position.x-tx,a.position.y-ty),abs(ang),c[0],c[7],c[35],len(cloud.particles),updates]
    writer.writerow(row); fh.flush()
    return row
def phase(name,duration,v=0.,w=0.):
    end=clock+duration
    wall=time.monotonic(); last=-1.; send=0.
    while clock<end:
        spin()
        if time.monotonic()-wall>180: raise RuntimeError('simulation clock timeout')
        if time.monotonic()-send>=.08: drive(v,w); send=time.monotonic()
        if clock-last>=.25: record(name); last=clock
    drive(); row=record(name+'_end')
    print(name, 'at',round(clock-t0,2),'error',round(row[11],3),'truth',row[5:7],'AMCL',row[8:10],'particles',row[16],flush=True)
    return row

wait_ready()
t0=clock
fh=open(out/'measurements.csv','w',newline='')
writer=csv.writer(fh)
writer.writerow(['phase','elapsed_sim_s','sim_time_s','truth_stamp_s','amcl_stamp_s','truth_map_x','truth_map_y','truth_yaw','amcl_x','amcl_y','amcl_yaw','position_error_m','yaw_error_rad','cov_x','cov_y','cov_yaw','particles','amcl_updates'])
rec=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','warning','-y','-f','x11grab','-framerate','10','-video_size','1600x900','-i',os.environ['DISPLAY'],'-c:v','libx264','-preset','ultrafast','-crf','27','-pix_fmt','yuv420p',str(out/'live.mp4')],stdin=subprocess.PIPE,stderr=open(out/'ffmpeg.log','w'))
try:
    phase('baseline',1.5); shot('01_baseline')
    tx,ty,ta,_=truth
    m=PoseWithCovarianceStamped(); m.header.frame_id='map'; m.header.stamp=node.get_clock().now().to_msg()
    m.pose.pose.position.x=tx+args.dx; m.pose.pose.position.y=ty+args.dy
    a=ta+args.dyaw; m.pose.pose.orientation.z=math.sin(a/2); m.pose.pose.orientation.w=math.cos(a/2)
    m.pose.covariance[0]=args.std**2; m.pose.covariance[7]=args.std**2; m.pose.covariance[35]=.4**2
    with open(out/'injected_pose.txt','w') as f:
        print('Single initialpose message; no later reset. Map-frame truth:',tx,ty,ta,'Submitted pose:',m.pose.pose.position.x,m.pose.pose.position.y,a,'Position error:',math.hypot(args.dx,args.dy),'XY standard deviation:',args.std,'Yaw standard deviation:',.4,file=f)
    before=updates; init.publish(m)
    start=time.monotonic()
    while updates==before:
        spin()
        if time.monotonic()-start>30: raise RuntimeError('AMCL did not publish after initialization')
    row=record('wrong_initial'); print('wrong initial',row,flush=True); shot('02_wrong_initial')
    phase('forward',7.,.15,0.); shot('03_after_forward')
    phase('rotate_left',4.5,0.,.35); shot('04_after_rotation')
    phase('rotate_right',4.5,0.,-.35)
    phase('forward_again',5.,.13,0.); shot('05_after_motion')
    phase('final_stop',2.); shot('06_final')
finally:
    for i in range(5): drive(); spin()
    fh.close()
    try: rec.communicate(b'q',timeout=15)
    except subprocess.TimeoutExpired: rec.terminate(); rec.wait(timeout=10)
    node.destroy_node(); rclpy.shutdown()
