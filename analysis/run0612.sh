#!/bin/bash
#SBATCH --job-name=vola
#SBATCH --nodes=1
#SBATCH --gres=gpu:0
#SBATCH --time=0-12:00:00
#SBATCH --mem=16000MB
#SBATCH --cpus-per-task=4
#SBATCH --output=/home/jongminkim/bkms/result0612.txt

source /home/jongminkim/.bashrc
source ~/anaconda/etc/profile.d/conda.sh
conda activate bkms
cd ~/bkms
srun python ~/bkms/run0612.py