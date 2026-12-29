unzip soniq-project.zip
mv -f soniq/* soniq/.gitignore .
rm -r soniq soniq-project.zip
git add -A
git commit -m "Add SONIQ foundation"
git push
